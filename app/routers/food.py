from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List, Optional

from app.db.session import get_db
from app.api.deps import get_current_user, require_permission, get_current_restaurant
from app.models.user import User
from app.models.company import Company
from app.models.food import FoodItem, FoodOrder, FoodOrderItem, OrderStatus
from app.schemas.food import FoodOrderCreate, FoodOrderResponse, FoodItemResponse, FoodItemCreate, FoodItemUpdate, RestaurantResponse

router = APIRouter(prefix="/food", tags=["Food Ordering"])


@router.get("/restaurants", response_model=List[RestaurantResponse])
async def get_restaurants(db: AsyncSession = Depends(get_db)):
    """
    Get the list of approved restaurants.
    """
    result = await db.execute(
        select(Company).where(
            Company.tenant_type == 'RESTAURANT',
            Company.approval_status == 'APPROVED'
        )
    )
    return result.scalars().all()

@router.get("/menu", response_model=List[FoodItemResponse])
async def get_menu(
    cursor: Optional[str] = Query(None, description="The ID of the last item from the previous page"),
    limit: int = Query(100, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """
    Get the available menu. This endpoint might not even need `get_current_user` 
    if the menu is public for the company.
    """

    query = select(FoodItem).where(FoodItem.is_available == True).order_by(FoodItem.id)
    if cursor:
        query = query.where(FoodItem.id > cursor)
        
    result = await db.execute(query.limit(limit))
    return result.scalars().all()

@router.post("/orders", response_model=FoodOrderResponse, status_code=status.HTTP_201_CREATED)
async def place_order(
    order_in: FoodOrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("order_food"))
):
    """
    Place a complex food order containing multiple items.
    """
    
    # 1. Create the parent 'Receipt' (FoodOrder)
    new_order = FoodOrder(
        user_id=current_user.id,
        total_price=0.0, # We will calculate this below
        status=OrderStatus.PENDING
    )
    db.add(new_order)
    await db.flush() # Flush generates the `new_order.id` without fully committing yet.
    
    total_cost = 0.0
    
    # 2. Process each line item requested in the JSON array
    for item_in in order_in.items:
        # Fetch the item from the DB to verify it exists and get its current price. Using pessimistic lock.
        result = await db.execute(select(FoodItem).where(FoodItem.id == item_in.food_item_id).with_for_update())
        food_item = result.scalar_one_or_none()
        
        if not food_item or not food_item.is_available:
            raise HTTPException(status_code=400, detail=f"Item {item_in.food_item_id} is unavailable")
            
        if food_item.stock < item_in.quantity:
            raise HTTPException(status_code=400, detail=f"Insufficient stock for item {food_item.name}")
        
        # Calculate cost and create the line item
        total_cost += (food_item.price * item_in.quantity)
        
        # Decrement stock
        food_item.stock -= item_in.quantity
        
        order_line = FoodOrderItem(
            order_id=new_order.id,
            food_item_id=food_item.id,
            quantity=item_in.quantity,
            price_at_time=food_item.price # Locks the price in historically!
        )
        db.add(order_line)
    
    # 3. Update the parent order total and commit the entire transaction safely
    new_order.total_price = total_cost
    await db.commit()
    
    # Refresh to ensure relationships (like .items) are loaded for the Pydantic response
    # (In async sqlalchemy, we often need to explicitly load relationships, but we'll 
    # keep it conceptually simple here)
    return new_order

@router.post("/menu", response_model=FoodItemResponse, status_code=status.HTTP_201_CREATED)
async def create_menu_item(
    item_in: FoodItemCreate,
    db: AsyncSession = Depends(get_db),
    current_restaurant: Company = Depends(get_current_restaurant)
):
    new_item = FoodItem(
        restaurant_id=current_restaurant.id,
        name=item_in.name,
        description=item_in.description,
        price=item_in.price,
        is_available=item_in.is_available,
        stock=item_in.stock
    )
    db.add(new_item)
    await db.commit()
    await db.refresh(new_item)
    return new_item

@router.put("/menu/{item_id}", response_model=FoodItemResponse)
async def update_menu_item(
    item_id: str,
    item_in: FoodItemUpdate,
    db: AsyncSession = Depends(get_db),
    current_restaurant: Company = Depends(get_current_restaurant)
):
    result = await db.execute(select(FoodItem).where(FoodItem.id == item_id))
    food_item = result.scalar_one_or_none()
    if not food_item:
        raise HTTPException(status_code=404, detail="Item not found")
    if food_item.restaurant_id != current_restaurant.id:
        raise HTTPException(status_code=403, detail="Not authorized to edit this item")
        
    update_data = item_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(food_item, field, value)
        
    await db.commit()
    await db.refresh(food_item)
    return food_item

@router.delete("/menu/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_menu_item(
    item_id: str,
    db: AsyncSession = Depends(get_db),
    current_restaurant: Company = Depends(get_current_restaurant)
):
    result = await db.execute(select(FoodItem).where(FoodItem.id == item_id))
    food_item = result.scalar_one_or_none()
    if not food_item:
        raise HTTPException(status_code=404, detail="Item not found")
    if food_item.restaurant_id != current_restaurant.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this item")
        
    await db.delete(food_item)
    await db.commit()
    return None
