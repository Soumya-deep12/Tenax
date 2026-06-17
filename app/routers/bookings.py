from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_
from typing import List, Optional
from datetime import datetime, timezone
from app.db.session import get_db
from app.api.deps import get_current_user, require_permission
from app.models.user import User
from app.models.booking import Booking, BookingStatus
from app.models.resource import Resource, ResourceType
from app.schemas.booking import BookingCreate, BookingResponse

router = APIRouter(prefix="/bookings", tags=["Bookings"])

@router.post("/", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
async def create_booking(
    booking_in: BookingCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Book a resource for a time window.
    """
    
    if booking_in.start_time < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=400,
            detail="Cannot book a time slot in the past."
        )

    # Fetch resource to check type and lock it to prevent concurrent overlapping bookings
    res_result = await db.execute(select(Resource).where(Resource.id == booking_in.resource_id).with_for_update())
    resource = res_result.scalar_one_or_none()
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found.")

    # Enforce RBAC permissions
    if not current_user.role:
        raise HTTPException(status_code=403, detail="User has no assigned role.")
    
    user_perms = [p.name for p in current_user.role.permissions]

    if resource.resource_type == ResourceType.MEETING_ROOM and "book_meeting_room" not in user_perms:
        raise HTTPException(status_code=403, detail="You do not have permission to book meeting rooms.")
    elif resource.resource_type == ResourceType.GAMES_TABLE and "book_games_table" not in user_perms:
        raise HTTPException(status_code=403, detail="You do not have permission to book games tables.")


    overlap = await db.execute(
        select(Booking).where(
            and_(
                Booking.resource_id == booking_in.resource_id,
                Booking.status == BookingStatus.CONFIRMED,
                Booking.start_time < booking_in.end_time,
                Booking.end_time > booking_in.start_time,
            )
        )
    )
    if overlap.scalar_one_or_none():
        raise HTTPException(
            status_code=400,
            detail="This time slot is already booked. Please choose a different slot."
        )

    db_booking = Booking(
        user_id=current_user.id,
        resource_id=booking_in.resource_id,
        start_time=booking_in.start_time,
        end_time=booking_in.end_time,
    )

    db.add(db_booking)
    await db.commit()
    await db.refresh(db_booking)
    return db_booking


@router.get("/my-bookings", response_model=List[BookingResponse])
async def get_my_bookings(
    cursor: Optional[str] = Query(None, description="The ID of the last item from the previous page"),
    limit: int = Query(100, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("book_meeting_room"))
):
    """
    Get all bookings for the currently logged-in user.
    """
    query = select(Booking).where(
        and_(
            Booking.user_id == current_user.id,
            Booking.end_time >= datetime.now(timezone.utc)
        )
    ).order_by(Booking.id)
    
    if cursor:
        query = query.where(Booking.id > cursor)
        
    result = await db.execute(query.limit(limit))
    return result.scalars().all()


@router.patch("/{booking_id}/cancel", response_model=BookingResponse)
async def cancel_booking(
    booking_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Cancel a confirmed booking.
    Only the user who created the booking can cancel it.
    """

    result = await db.execute(select(Booking).where(Booking.id == booking_id))
    booking = result.scalar_one_or_none()

    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found.")

    if booking.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to cancel this booking.")

    if booking.status == BookingStatus.CANCELLED:
        raise HTTPException(status_code=400, detail="Booking is already cancelled.")

    booking.status = BookingStatus.CANCELLED
    await db.commit()
    await db.refresh(booking)
    return booking
