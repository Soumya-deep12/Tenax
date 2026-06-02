from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_
from typing import List
from datetime import date, datetime, time, timedelta, timezone

from app.db.session import get_db
from app.api.deps import get_current_user, require_permission
from app.models.user import User
from app.models.resource import Resource
from app.models.booking import Booking, BookingStatus
from app.schemas.resource import ResourceResponse

router = APIRouter(prefix="/resources", tags=["Resources"])


# Slot configuration: 1-hour blocks from SLOT_START to SLOT_END (exclusive).
SLOT_START_HOUR = 9   # 09:00
SLOT_END_HOUR   = 20  # 17:00 (last slot starts at 20:00)


@router.get("/", response_model=List[ResourceResponse])
async def list_resources(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("book_meeting_room"))
):
    """
    List all available resources.
    """
    result = await db.execute(select(Resource))
    return result.scalars().all()


@router.get("/{resource_id}/availability")
async def get_availability(
    resource_id: str,
    date: date = Query(..., description="Date to check in YYYY-MM-DD format"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("book_meeting_room"))
):
    """
    Returns a list of free 1-hour time slots for the given resource on the given date.

    Slots run from SLOT_START_HOUR to SLOT_END_HOUR (UTC).
    A slot is excluded if it overlaps any CONFIRMED booking.
    """
    
    # Verify resource exists
    result = await db.execute(select(Resource).where(Resource.id == resource_id))
    resource = result.scalar_one_or_none()
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found.")

    # Build all candidate slots for the day (UTC-aware datetimes)
    slots = []
    for hour in range(SLOT_START_HOUR, SLOT_END_HOUR):
        slot_start = datetime.combine(date, time(hour, 0), tzinfo=timezone.utc)
        slot_end   = datetime.combine(date, time(hour + 1, 0), tzinfo=timezone.utc)
        slots.append((slot_start, slot_end))

    # Fetch all CONFIRMED bookings for this resource on this date
    day_start = datetime.combine(date, time(0, 0), tzinfo=timezone.utc)
    day_end   = datetime.combine(date, time(23, 59, 59), tzinfo=timezone.utc)

    bookings_result = await db.execute(
        select(Booking).where(
            and_(
                Booking.resource_id == resource_id,
                Booking.status == BookingStatus.CONFIRMED,
                Booking.start_time < day_end,
                Booking.end_time > day_start,
            )
        )
    )
    booked = bookings_result.scalars().all()

    # Filter: keep only slots with no overlap
    def overlaps(slot_start, slot_end, booking):
        return booking.start_time < slot_end and booking.end_time > slot_start

    available = []
    now = datetime.now(timezone.utc)
    for slot_start, slot_end in slots:
        if slot_start < now:
            continue
        if not any(overlaps(slot_start, slot_end, b) for b in booked):
            available.append({
                "start_time": slot_start.isoformat(),
                "end_time":   slot_end.isoformat(),
                "label":      f"{slot_start.strftime('%H:%M')} - {slot_end.strftime('%H:%M')}",
            })

    return available
