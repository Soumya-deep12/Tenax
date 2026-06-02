import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base_class import Base


class Company(Base):
    """
    Represents a tenant / company that can register and log in independently.
    Users (employees) belong to a Company via company_id.
    """

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)

    # Login credentials for the company itself
    email: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)

    # Tenant metadata
    tenant_type: Mapped[str] = mapped_column(String(50), default="COMPANY", server_default="COMPANY")
    approval_status: Mapped[str] = mapped_column(String(50), default="PENDING", server_default="APPROVED")

    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationship — all users belonging to this company
    users: Mapped[list["User"]] = relationship("User", back_populates="company")
