from pydantic import BaseModel, EmailStr, ConfigDict
from datetime import datetime
from typing import Optional


class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None
    is_active: bool = True


class UserCreate(UserBase):
    password: str
    role_id: str
    # company_id is not accepted from the request body — it is pulled
    # from the authenticated Company's JWT token at the endpoint level.


class UserResponse(UserBase):
    id: str
    company_id: str
    role_id: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
