import uuid
from typing import List, TYPE_CHECKING
from sqlalchemy import String, ForeignKey, Table, Column
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base_class import Base

if TYPE_CHECKING:
    from app.models.company import Company
    from app.models.user import User

# Association table for Many-to-Many relationship between Role and Permission
role_permission = Table(
    "role_permission",
    Base.metadata,
    Column("role_id", String(36), ForeignKey("role.id", ondelete="CASCADE"), primary_key=True),
    Column("permission_id", String(36), ForeignKey("permission.id", ondelete="CASCADE"), primary_key=True),
)

class Permission(Base):
    """
    Represents a specific action or permission in the system (e.g., 'book_meeting_room').
    """
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)


class Role(Base):
    """
    Represents a group of permissions that can be assigned to a User within a Company.
    """
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    
    # Each role belongs to a specific company
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("company.id", ondelete="CASCADE"), nullable=False, index=True
    )
    
    company: Mapped["Company"] = relationship("Company")
    permissions: Mapped[List["Permission"]] = relationship(
        "Permission", secondary=role_permission, lazy="selectin"
    )
    users: Mapped[List["User"]] = relationship("User", back_populates="role")
