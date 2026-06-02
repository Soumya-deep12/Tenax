import uuid
import enum
from datetime import datetime
from sqlalchemy import String, DateTime, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base_class import Base
from app.models.user import User
from app.models.resource import Resource

class BookingStatus(str, enum.Enum):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"

class Booking(Base):
    """
    Booking model with strict SQLAlchemy 2.0 relationships.
    """
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("user.id"), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(36), ForeignKey("resource.id"), nullable=False)
    
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    
    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus, name="bookingstatus_enum", create_type=False), default=BookingStatus.CONFIRMED
    )

    # Relationships using Type Hinting
    user: Mapped["User"] = relationship("User", backref="bookings")
    resource: Mapped["Resource"] = relationship("Resource", backref="bookings")
