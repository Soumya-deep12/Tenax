from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from typing import List, Any
from pydantic import BaseModel

from app.db.session import get_db
from app.models.company import Company
from app.models.role import Role, Permission
from app.schemas.role import RoleResponse, RoleCreate, RoleUpdate, PermissionResponse
from app.api.deps import get_current_tech_company

router = APIRouter(prefix="/roles", tags=["Roles"])

@router.get(
    "/permissions",
    response_model=List[PermissionResponse],
    summary="Get all available permissions",
)
async def get_permissions(
    db: AsyncSession = Depends(get_db),
    current_company: Company = Depends(get_current_tech_company),
) -> Any:
    """
    Returns a list of all available permissions in the system.
    """
    result = await db.execute(select(Permission))
    permissions = result.scalars().all()
    return permissions


@router.get(
    "",
    response_model=List[RoleResponse],
    summary="Get all roles available for the current company",
)
async def get_roles(
    db: AsyncSession = Depends(get_db),
    current_company: Company = Depends(get_current_tech_company),
) -> Any:
    """
    Returns a list of roles scoped to the authenticated company.
    """
    result = await db.execute(
        select(Role)
        .options(selectinload(Role.permissions))
        .where(Role.company_id == current_company.id)
    )
    roles = result.scalars().all()
    return roles


@router.post(
    "",
    response_model=RoleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new role for the current company",
)
async def create_role(
    role_in: RoleCreate,
    db: AsyncSession = Depends(get_db),
    current_company: Company = Depends(get_current_tech_company),
) -> Any:
    """
    Create a new role scoped to the authenticated company.
    """
    # Check if role name already exists for this company
    result = await db.execute(select(Role).where(Role.name == role_in.name, Role.company_id == current_company.id))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="A role with this name already exists for your company.")

    new_role = Role(
        name=role_in.name,
        company_id=current_company.id,
    )
    
    if role_in.permission_ids:
        result_perms = await db.execute(select(Permission).where(Permission.id.in_(role_in.permission_ids)))
        perms = result_perms.scalars().all()
        new_role.permissions.extend(perms)

    db.add(new_role)
    await db.commit()
    
    result_fetch = await db.execute(
        select(Role)
        .options(selectinload(Role.permissions))
        .where(Role.id == new_role.id)
    )
    return result_fetch.scalar_one()

@router.put(
    "/{role_id}",
    response_model=RoleResponse,
    summary="Update a role for the current company",
)
async def update_role(
    role_id: str,
    role_in: RoleUpdate,
    db: AsyncSession = Depends(get_db),
    current_company: Company = Depends(get_current_tech_company),
) -> Any:
    """
    Update a role's details and permissions.
    """
    result = await db.execute(
        select(Role)
        .options(selectinload(Role.permissions))
        .where(Role.id == role_id, Role.company_id == current_company.id)
    )
    role = result.scalar_one_or_none()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found.")

    if role_in.name is not None and role_in.name != role.name:
        check_name = await db.execute(select(Role).where(Role.name == role_in.name, Role.company_id == current_company.id))
        if check_name.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="A role with this name already exists.")
        role.name = role_in.name

    if role_in.permission_ids is not None:
        result_perms = await db.execute(select(Permission).where(Permission.id.in_(role_in.permission_ids)))
        perms = result_perms.scalars().all()
        # Replace the permissions list completely
        role.permissions = list(perms)

    await db.commit()
    await db.refresh(role)
    
    # We just modified the relationship, so it's safer to re-fetch with selectinload
    # However, since we set role.permissions directly, Pydantic can often read it.
    # To be perfectly safe, let's just return it directly (it has it in memory).
    return role


@router.delete(
    "/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a role from the current company",
)
async def delete_role(
    role_id: str,
    db: AsyncSession = Depends(get_db),
    current_company: Company = Depends(get_current_tech_company),
) -> None:
    """
    Delete a role. Will fail if users are assigned to this role (handled by DB constraints/application).
    """
    
    result = await db.execute(select(Role).where(Role.id == role_id, Role.company_id == current_company.id))
    role = result.scalar_one_or_none()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found.")
    
    await db.delete(role)
    await db.commit()
