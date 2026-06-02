from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from datetime import datetime
from app.models.food import OrderStatus

# Restaurants
class RestaurantResponse(BaseModel):
    id: str
    name: str

    model_config = ConfigDict(from_attributes=True)

# Food Items (Menu) 
class FoodItemBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    is_available: bool = True

class FoodItemCreate(FoodItemBase):
    stock: int = 250

class FoodItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    is_available: Optional[bool] = None
    stock: Optional[int] = None

class FoodItemResponse(FoodItemBase):
    id: str
    restaurant_id: str
    stock: int
    model_config = ConfigDict(from_attributes=True)

# --- Orders ---
# When ordering, the frontend just needs to send us a list of what they want and how many.
# e.g. [{"food_item_id": "uuid-1", "quantity": 2}]
class OrderItemCreate(BaseModel):
    food_item_id: str
    quantity: int = 1

# The payload to create a full order
class FoodOrderCreate(BaseModel):
    items: List[OrderItemCreate]

# --- Responses ---
# We want nested responses so the frontend can easily display the receipt.
class FoodOrderItemResponse(BaseModel):
    id: str
    food_item_id: str
    quantity: int
    price_at_time: float
    model_config = ConfigDict(from_attributes=True)

class FoodOrderResponse(BaseModel):
    id: str
    user_id: str
    total_price: float
    status: OrderStatus
    created_at: datetime
    items: List[FoodOrderItemResponse] 
    model_config = ConfigDict(from_attributes=True)
