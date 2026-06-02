from pydantic import BaseModel, EmailStr, ConfigDict
from datetime import datetime

class SuperuserBase(BaseModel):
    email: EmailStr

class SuperuserCreate(SuperuserBase):
    password: str

class SuperuserResponse(SuperuserBase):
    id: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
