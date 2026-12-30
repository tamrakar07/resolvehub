"""Pydantic request/response schemas (input validation + API contract)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from .models import Category, Priority, Role, TicketStatus


# ---------- Users / auth ----------

class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: Role
    is_active: bool
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Tickets ----------

class TicketCreate(BaseModel):
    title: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=10, max_length=5000)
    category: Category = Category.OTHER
    priority: Priority = Priority.MEDIUM
    due_date: datetime | None = None


class TicketUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=5, max_length=200)
    description: str | None = Field(default=None, min_length=10, max_length=5000)
    category: Category | None = None
    priority: Priority | None = None
    due_date: datetime | None = None


class TicketAssign(BaseModel):
    assignee_id: int | None  # null unassigns the ticket


class TicketStatusUpdate(BaseModel):
    status: TicketStatus


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    category: Category
    priority: Priority
    status: TicketStatus
    requester_id: int
    assignee_id: int | None
    requester: UserOut
    assignee: UserOut | None
    due_date: datetime | None
    is_overdue: bool
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None


class TicketList(BaseModel):
    items: list[TicketOut]
    total: int
    page: int
    page_size: int
    total_pages: int


# ---------- Comments / activity ----------

class CommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=3000)


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    author: UserOut
    body: str
    created_at: datetime


class ActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    actor: UserOut | None
    action: str
    created_at: datetime


# ---------- Dashboard ----------

class AgentWorkload(BaseModel):
    agent_id: int
    agent_name: str
    open_tickets: int
    resolved_tickets: int


class DashboardStats(BaseModel):
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int
    overdue_tickets: int
    unassigned_tickets: int
    by_status: dict[str, int]
    by_priority: dict[str, int]
    by_category: dict[str, int]
    agent_workload: list[AgentWorkload]
    recent_tickets: list[TicketOut]
