import uuid
from datetime import datetime
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base_class import Base

if TYPE_CHECKING:
    from app.models.company import Company
    from app.models.role import Role


class User(Base):
    """
    Represents an employee / user who belongs to a Company (tenant).
    Table name stays as 'user'.
    """

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)

    full_name: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Multi-tenancy: every user belongs to exactly one company
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("company.id", ondelete="CASCADE"), nullable=False, index=True
    )
    company: Mapped["Company"] = relationship("Company", back_populates="users")

    # Role assignment for RBAC
    role_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("role.id", ondelete="SET NULL"), nullable=True, index=True
    )
    role: Mapped[Optional["Role"]] = relationship("Role", back_populates="users", lazy="selectin")
