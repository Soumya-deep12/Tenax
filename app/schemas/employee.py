from pydantic import BaseModel, ConfigDict
from typing import Optional

class EmployeeResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    role_id: Optional[str] = None
    role_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class RoleUpdateRequest(BaseModel):
    role_id: str
