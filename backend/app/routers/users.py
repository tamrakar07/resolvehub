"""User listing for assignment (admin/agent only)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Role, User
from ..schemas import UserOut
from ..security import require_roles

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=list[UserOut])
def list_users(
    role: Role | None = Query(default=None, description="Filter by role, e.g. agent"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(Role.ADMIN, Role.AGENT)),
):
    stmt = select(User).where(User.is_active.is_(True)).order_by(User.name)
    if role is not None:
        stmt = stmt.where(User.role == role.value)
    return db.scalars(stmt).all()
