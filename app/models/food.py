import uuid
import enum
from datetime import datetime, date
from typing import Optional, List
from sqlalchemy import String, Boolean, Float, DateTime, ForeignKey, Enum, Integer, Date
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.db.base_class import Base
from app.models.user import User

class OrderStatus(str, enum.Enum):
    PENDING = "PENDING"
    PREPARING = "PREPARING"
    READY = "READY"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"

class FoodItem(Base):
    """
    Catalog of food items.
    """
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    restaurant_id: Mapped[str] = mapped_column(String(36), ForeignKey("company.id"), nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)
    stock: Mapped[int] = mapped_column(Integer, default=250, nullable=False)
    restaurant: Mapped["Company"] = relationship("Company")

class FoodOrder(Base):
    """
    The main receipt.
    """
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("user.id"), nullable=False)
    
    total_price: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus, name="orderstatus_enum", create_type=False), default=OrderStatus.PENDING
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped["User"] = relationship("User", backref="food_orders")
    
    # Notice the List typing for the relationship
    items: Mapped[List["FoodOrderItem"]] = relationship("FoodOrderItem", backref="order", cascade="all, delete-orphan")

class FoodOrderItem(Base):
    """
    Individual line items.
    """

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("foodorder.id"), nullable=False)
    food_item_id: Mapped[str] = mapped_column(String(36), ForeignKey("fooditem.id"), nullable=False)
    
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    price_at_time: Mapped[float] = mapped_column(Float, nullable=False)

    food_item: Mapped["FoodItem"] = relationship("FoodItem")
