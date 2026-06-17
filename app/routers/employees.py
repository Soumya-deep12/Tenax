from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List, Any, Optional
from pydantic import BaseModel

from app.db.session import get_db
from app.models.company import Company
from app.models.user import User
from app.models.role import Role
from app.schemas.employee import EmployeeResponse, RoleUpdateRequest
from app.api.deps import get_current_tech_company

router = APIRouter(prefix="/employees", tags=["Employees"])

@router.get(
    "",
    response_model=List[EmployeeResponse],
    summary="Get all employees for the current company",
)
async def get_employees(
    cursor: Optional[str] = Query(None, description="The ID of the last item from the previous page"),
    limit: int = Query(100, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_company: Company = Depends(get_current_tech_company),
) -> Any:
    """
    Returns a list of employees (Users) scoped to the authenticated company.
    """
    query = select(User).where(User.company_id == current_company.id).order_by(User.id)
    if cursor:
        query = query.where(User.id > cursor)
        
    result = await db.execute(query.limit(limit))
    users = result.scalars().all()
    
    # Map to response with role name (which is eager loaded)
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role_id": u.role_id,
            "role_name": u.role.name if u.role else None
        }
        for u in users
    ]

@router.patch(
    "/{user_id}/role",
    response_model=EmployeeResponse,
    summary="Update an employee's role",
)
async def update_employee_role(
    user_id: str,
    update_req: RoleUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_company: Company = Depends(get_current_tech_company),
) -> Any:
    """
    Updates the role_id of the specified user.
    """
    # Fetch user
    result_user = await db.execute(
        select(User).where(User.id == user_id, User.company_id == current_company.id)
    )
    user = result_user.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    # Validate role
    result_role = await db.execute(
        select(Role).where(Role.id == update_req.role_id, Role.company_id == current_company.id)
    )
    role = result_role.scalar_one_or_none()
    if not role:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role selected.")

    user.role_id = role.id
    await db.commit()
    await db.refresh(user)

    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role_id": user.role_id,
        "role_name": user.role.name if user.role else None
    }
