from pydantic import BaseModel, ConfigDict
from typing import Optional
from app.models.resource import ResourceType

# Base properties shared across all Resource schemas
class ResourceBase(BaseModel):
    name: str
    resource_type: ResourceType # Re-using the Enum we defined in the SQLAlchemy model
    capacity: Optional[int] = None

class ResourceCreate(ResourceBase):
    pass

class ResourceUpdate(BaseModel):
    name: Optional[str] = None
    resource_type: Optional[ResourceType] = None
    capacity: Optional[int] = None

# Schema for sending resource data to the frontend
class ResourceResponse(ResourceBase):
    id: str
    
    # Allows reading from the SQLAlchemy model
    model_config = ConfigDict(from_attributes=True)
