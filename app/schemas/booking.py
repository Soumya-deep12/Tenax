from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional
from app.models.booking import BookingStatus

# Base properties
class BookingBase(BaseModel):
    resource_id: str
    start_time: datetime
    end_time: datetime

# The payload the frontend sends when a user wants to book a room.
# Note: We do NOT include `user_id` here. Why? For security.
# We will pull the `user_id` directly from the secure Auth Token of the logged-in user.
# If we let the frontend send `user_id`, a hacker could book rooms on behalf of other people!
class BookingCreate(BookingBase):
    pass

# The response we send back to the frontend
class BookingResponse(BookingBase):
    id: str
    user_id: str # Now it's safe to show who booked it
    status: BookingStatus
    
    model_config = ConfigDict(from_attributes=True)
