"""Ticket CRUD, assignment, status changes, comments and activity."""

import math
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..models import (
    Activity,
    Category,
    Comment,
    Priority,
    Role,
    Ticket,
    TicketStatus,
    User,
    utcnow,
)
from ..schemas import (
    ActivityOut,
    CommentCreate,
    CommentOut,
    TicketAssign,
    TicketCreate,
    TicketList,
    TicketOut,
    TicketStatusUpdate,
    TicketUpdate,
)
from ..security import get_current_user, require_roles

router = APIRouter(prefix="/tickets", tags=["Tickets"])

# Default SLA window per priority, used when no due date is supplied.
SLA_HOURS = {
    Priority.CRITICAL.value: 4,
    Priority.HIGH.value: 24,
    Priority.MEDIUM.value: 72,
    Priority.LOW.value: 24 * 7,
}


def log_activity(db: Session, ticket: Ticket, actor: User, action: str) -> None:
    db.add(Activity(ticket_id=ticket.id, actor_id=actor.id, action=action))


def get_ticket_or_404(db: Session, ticket_id: int) -> Ticket:
    ticket = db.scalar(
        select(Ticket)
        .options(joinedload(Ticket.requester), joinedload(Ticket.assignee))
        .where(Ticket.id == ticket_id)
    )
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


def ensure_can_view(ticket: Ticket, user: User) -> None:
    """Employees only see their own tickets; agents/admins see all."""
    if user.role == Role.EMPLOYEE.value and ticket.requester_id != user.id:
        raise HTTPException(status_code=403, detail="You can only access your own tickets")


@router.get("", response_model=TicketList)
def list_tickets(
    search: str | None = Query(default=None, description="Search title/description"),
    status_filter: TicketStatus | None = Query(default=None, alias="status"),
    priority: Priority | None = None,
    category: Category | None = None,
    assignee_id: int | None = None,
    unassigned: bool = False,
    overdue: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Ticket).options(joinedload(Ticket.requester), joinedload(Ticket.assignee))
    count_stmt = select(func.count(Ticket.id))

    conditions = []
    if current_user.role == Role.EMPLOYEE.value:
        conditions.append(Ticket.requester_id == current_user.id)
    if search:
        like = f"%{search.strip()}%"
        conditions.append(or_(Ticket.title.ilike(like), Ticket.description.ilike(like)))
    if status_filter:
        conditions.append(Ticket.status == status_filter.value)
    if priority:
        conditions.append(Ticket.priority == priority.value)
    if category:
        conditions.append(Ticket.category == category.value)
    if assignee_id is not None:
        conditions.append(Ticket.assignee_id == assignee_id)
    if unassigned:
        conditions.append(Ticket.assignee_id.is_(None))
    if overdue:
        conditions.append(Ticket.due_date.is_not(None))
        conditions.append(Ticket.due_date < utcnow())
        conditions.append(
            Ticket.status.not_in([TicketStatus.RESOLVED.value, TicketStatus.CLOSED.value])
        )

    for condition in conditions:
        stmt = stmt.where(condition)
        count_stmt = count_stmt.where(condition)

    total = db.scalar(count_stmt) or 0
    items = db.scalars(
        stmt.order_by(Ticket.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return TicketList(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )


@router.post("", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    due_date = payload.due_date or (
        utcnow() + timedelta(hours=SLA_HOURS[payload.priority.value])
    )
    ticket = Ticket(
        title=payload.title.strip(),
        description=payload.description.strip(),
        category=payload.category.value,
        priority=payload.priority.value,
        status=TicketStatus.OPEN.value,
        requester_id=current_user.id,
        due_date=due_date,
    )
    db.add(ticket)
    db.flush()
    log_activity(db, ticket, current_user, f"Ticket created by {current_user.name}")
    db.commit()
    return get_ticket_or_404(db, ticket.id)


@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = get_ticket_or_404(db, ticket_id)
    ensure_can_view(ticket, current_user)
    return ticket


@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(
    ticket_id: int,
    payload: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = get_ticket_or_404(db, ticket_id)
    ensure_can_view(ticket, current_user)
    if ticket.status == TicketStatus.CLOSED.value and current_user.role == Role.EMPLOYEE.value:
        raise HTTPException(status_code=400, detail="Closed tickets cannot be edited")

    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        if hasattr(value, "value"):  # enum -> stored string
            value = value.value
        setattr(ticket, field, value)
    if changes:
        log_activity(db, ticket, current_user, f"Ticket updated by {current_user.name}")
    db.commit()
    return get_ticket_or_404(db, ticket.id)


@router.delete("/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(Role.ADMIN)),
):
    ticket = get_ticket_or_404(db, ticket_id)
    db.delete(ticket)
    db.commit()


@router.post("/{ticket_id}/assign", response_model=TicketOut)
def assign_ticket(
    ticket_id: int,
    payload: TicketAssign,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(Role.ADMIN, Role.AGENT)),
):
    ticket = get_ticket_or_404(db, ticket_id)
    if payload.assignee_id is None:
        ticket.assignee_id = None
        log_activity(db, ticket, current_user, f"Ticket unassigned by {current_user.name}")
    else:
        assignee = db.get(User, payload.assignee_id)
        if assignee is None or not assignee.is_active:
            raise HTTPException(status_code=404, detail="Assignee not found")
        if assignee.role not in (Role.ADMIN.value, Role.AGENT.value):
            raise HTTPException(status_code=400, detail="Tickets can only be assigned to agents or admins")
        ticket.assignee_id = assignee.id
        if ticket.status == TicketStatus.OPEN.value:
            ticket.status = TicketStatus.IN_PROGRESS.value
        log_activity(
            db, ticket, current_user,
            f"Assigned to {assignee.name} by {current_user.name}",
        )
    db.commit()
    return get_ticket_or_404(db, ticket.id)


@router.patch("/{ticket_id}/status", response_model=TicketOut)
def update_status(
    ticket_id: int,
    payload: TicketStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = get_ticket_or_404(db, ticket_id)
    ensure_can_view(ticket, current_user)
    # Employees may only close/reopen their own ticket; workflow statuses are
    # for agents/admins.
    if current_user.role == Role.EMPLOYEE.value and payload.status not in (
        TicketStatus.CLOSED,
        TicketStatus.OPEN,
    ):
        raise HTTPException(
            status_code=403,
            detail="Employees can only close or reopen their own tickets",
        )
    old_status = ticket.status
    ticket.status = payload.status.value
    ticket.resolved_at = (
        utcnow() if payload.status in (TicketStatus.RESOLVED, TicketStatus.CLOSED) else None
    )
    log_activity(
        db, ticket, current_user,
        f"Status changed from {old_status} to {payload.status.value} by {current_user.name}",
    )
    db.commit()
    return get_ticket_or_404(db, ticket.id)


@router.get("/{ticket_id}/comments", response_model=list[CommentOut])
def list_comments(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = get_ticket_or_404(db, ticket_id)
    ensure_can_view(ticket, current_user)
    return db.scalars(
        select(Comment)
        .options(joinedload(Comment.author))
        .where(Comment.ticket_id == ticket_id)
        .order_by(Comment.created_at)
    ).all()


@router.post("/{ticket_id}/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
def add_comment(
    ticket_id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = get_ticket_or_404(db, ticket_id)
    ensure_can_view(ticket, current_user)
    comment = Comment(ticket_id=ticket.id, author_id=current_user.id, body=payload.body.strip())
    db.add(comment)
    log_activity(db, ticket, current_user, f"Comment added by {current_user.name}")
    db.commit()
    db.refresh(comment)
    # Reload with author for the response schema.
    return db.scalar(
        select(Comment).options(joinedload(Comment.author)).where(Comment.id == comment.id)
    )


@router.get("/{ticket_id}/activity", response_model=list[ActivityOut])
def list_activity(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = get_ticket_or_404(db, ticket_id)
    ensure_can_view(ticket, current_user)
    return db.scalars(
        select(Activity)
        .options(joinedload(Activity.actor))
        .where(Activity.ticket_id == ticket_id)
        .order_by(Activity.created_at.desc())
    ).all()
