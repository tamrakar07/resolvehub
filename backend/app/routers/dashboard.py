"""Dashboard statistics.

Admins/agents see organisation-wide numbers; employees see stats for their
own tickets only.
"""

from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..models import Category, Priority, Role, Ticket, TicketStatus, User, utcnow
from ..schemas import AgentWorkload, DashboardStats
from ..security import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStats)
def dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Ticket)
    if current_user.role == Role.EMPLOYEE.value:
        stmt = stmt.where(Ticket.requester_id == current_user.id)
    tickets = db.scalars(stmt).all()

    by_status = Counter(t.status for t in tickets)
    by_priority = Counter(t.priority for t in tickets)
    by_category = Counter(t.category for t in tickets)
    now = utcnow()

    def is_overdue(ticket: Ticket) -> bool:
        if ticket.due_date is None or ticket.status in (
            TicketStatus.RESOLVED.value,
            TicketStatus.CLOSED.value,
        ):
            return False
        due = ticket.due_date
        if due.tzinfo is None:
            from datetime import timezone

            due = due.replace(tzinfo=timezone.utc)
        return due < now

    # Agent workload is only meaningful for admin/agent views.
    workload: list[AgentWorkload] = []
    if current_user.role in (Role.ADMIN.value, Role.AGENT.value):
        agents = db.scalars(
            select(User).where(User.role.in_([Role.AGENT.value, Role.ADMIN.value]))
        ).all()
        for agent in agents:
            assigned = [t for t in tickets if t.assignee_id == agent.id]
            workload.append(
                AgentWorkload(
                    agent_id=agent.id,
                    agent_name=agent.name,
                    open_tickets=sum(
                        1 for t in assigned
                        if t.status in (TicketStatus.OPEN.value, TicketStatus.IN_PROGRESS.value)
                    ),
                    resolved_tickets=sum(
                        1 for t in assigned
                        if t.status in (TicketStatus.RESOLVED.value, TicketStatus.CLOSED.value)
                    ),
                )
            )

    recent_stmt = (
        select(Ticket)
        .options(joinedload(Ticket.requester), joinedload(Ticket.assignee))
        .order_by(Ticket.created_at.desc())
        .limit(5)
    )
    if current_user.role == Role.EMPLOYEE.value:
        recent_stmt = recent_stmt.where(Ticket.requester_id == current_user.id)
    recent = db.scalars(recent_stmt).all()

    return DashboardStats(
        total_tickets=len(tickets),
        open_tickets=by_status.get(TicketStatus.OPEN.value, 0),
        in_progress_tickets=by_status.get(TicketStatus.IN_PROGRESS.value, 0),
        resolved_tickets=by_status.get(TicketStatus.RESOLVED.value, 0),
        closed_tickets=by_status.get(TicketStatus.CLOSED.value, 0),
        overdue_tickets=sum(1 for t in tickets if is_overdue(t)),
        unassigned_tickets=sum(1 for t in tickets if t.assignee_id is None),
        by_status={s.value: by_status.get(s.value, 0) for s in TicketStatus},
        by_priority={p.value: by_priority.get(p.value, 0) for p in Priority},
        by_category={c.value: by_category.get(c.value, 0) for c in Category},
        agent_workload=workload,
        recent_tickets=recent,
    )
