from pydantic import BaseModel, EmailStr, ConfigDict
from datetime import datetime


class CompanyBase(BaseModel):
    name: str
    email: EmailStr


class CompanyCreate(CompanyBase):
    password: str
    tenant_type: str = "COMPANY"


class CompanyResponse(CompanyBase):
    id: str
    tenant_type: str
    approval_status: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
