from pydantic import BaseModel, ConfigDict
from typing import Optional, List

class PermissionResponse(BaseModel):
    id: str
    name: str

    model_config = ConfigDict(from_attributes=True)

class RoleBase(BaseModel):
    name: str

class RoleCreate(RoleBase):
    permission_ids: Optional[List[str]] = []

class RoleUpdate(BaseModel):
    name: Optional[str] = None
    permission_ids: Optional[List[str]] = None

class RoleResponse(RoleBase):
    id: str
    permissions: List[PermissionResponse] = []

    model_config = ConfigDict(from_attributes=True)
