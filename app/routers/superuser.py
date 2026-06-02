from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List, Any

from app.db.session import get_db
from app.models.company import Company
from app.models.superuser import Superuser
from app.models.resource import Resource
from app.schemas.company import CompanyResponse
from app.schemas.resource import ResourceResponse, ResourceCreate, ResourceUpdate
from app.api.deps import get_current_superuser

router = APIRouter(prefix="/superuser", tags=["Superuser"])

@router.get(
    "/applications",
    response_model=List[CompanyResponse],
    summary="List all pending applications",
)
async def get_pending_applications(
    db: AsyncSession = Depends(get_db),
    current_superuser: Superuser = Depends(get_current_superuser),
) -> Any:
    """
    Returns a list of all tenants (companies/restaurants) that are PENDING approval.
    """
    result = await db.execute(select(Company).where(Company.approval_status == "PENDING"))
    return result.scalars().all()


@router.post(
    "/applications/{tenant_id}/approve",
    response_model=CompanyResponse,
    summary="Approve a pending tenant application",
)
async def approve_tenant(
    tenant_id: str,
    db: AsyncSession = Depends(get_db),
    current_superuser: Superuser = Depends(get_current_superuser),
) -> Any:
    """
    Approves a tenant, changing their status to APPROVED and making them active.
    """
    result = await db.execute(select(Company).where(Company.id == tenant_id))
    company = result.scalar_one_or_none()
    
    if not company:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")
    
    if company.approval_status != "PENDING":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tenant is not pending.")
    
    company.approval_status = "APPROVED"
    company.is_active = True
    
    await db.commit()
    await db.refresh(company)
    return company


@router.post(
    "/applications/{tenant_id}/deny",
    response_model=CompanyResponse,
    summary="Deny a pending tenant application",
)
async def deny_tenant(
    tenant_id: str,
    db: AsyncSession = Depends(get_db),
    current_superuser: Superuser = Depends(get_current_superuser),
) -> Any:
    """
    Denies a tenant application, changing their status to REJECTED.
    """
    result = await db.execute(select(Company).where(Company.id == tenant_id))
    company = result.scalar_one_or_none()
    
    if not company:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")
    
    if company.approval_status != "PENDING":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tenant is not pending.")
    
    company.approval_status = "REJECTED"
    company.is_active = False
    
    await db.commit()
    await db.refresh(company)
    return company


@router.get(
    "/tenants",
    response_model=List[CompanyResponse],
    summary="List all approved tenants",
)
async def get_all_tenants(
    db: AsyncSession = Depends(get_db),
    current_superuser: Superuser = Depends(get_current_superuser),
) -> Any:
    """
    Returns a list of all active/approved tenants on the platform.
    """
    result = await db.execute(select(Company).where(Company.approval_status == "APPROVED"))
    return result.scalars().all()


@router.delete(
    "/tenants/{tenant_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a tenant",
)
async def delete_tenant(
    tenant_id: str,
    db: AsyncSession = Depends(get_db),
    current_superuser: Superuser = Depends(get_current_superuser),
) -> None:
    """
    Deletes a tenant completely, cascading to delete all associated users and roles.
    """
    
    result = await db.execute(select(Company).where(Company.id == tenant_id))
    company = result.scalar_one_or_none()
    
    if not company:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found.")
    
    await db.delete(company)
    await db.commit()


@router.get(
    "/resources",
    response_model=List[ResourceResponse],
    summary="List all resources",
)
async def get_all_resources(
    db: AsyncSession = Depends(get_db),
    current_superuser: Superuser = Depends(get_current_superuser),
) -> Any:
    """
    Returns a list of all resources in the system.
    """

    result = await db.execute(select(Resource))
    return result.scalars().all()


@router.post(
    "/resources",
    response_model=ResourceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new resource",
)
async def create_resource(
    resource_in: ResourceCreate,
    db: AsyncSession = Depends(get_db),
    current_superuser: Superuser = Depends(get_current_superuser),
) -> Any:
    """
    Create a new physical resource (e.g., meeting room, games table).
    """

    new_resource = Resource(
        name=resource_in.name,
        resource_type=resource_in.resource_type,
        capacity=resource_in.capacity,
    )
    db.add(new_resource)
    await db.commit()
    await db.refresh(new_resource)
    return new_resource


@router.put(
    "/resources/{resource_id}",
    response_model=ResourceResponse,
    summary="Update a resource",
)
async def update_resource(
    resource_id: str,
    resource_in: ResourceUpdate,
    db: AsyncSession = Depends(get_db),
    current_superuser: Superuser = Depends(get_current_superuser),
) -> Any:
    """
    Update a resource's details.
    """

    result = await db.execute(select(Resource).where(Resource.id == resource_id))
    resource = result.scalar_one_or_none()
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found.")

    if resource_in.name is not None:
        resource.name = resource_in.name
    if resource_in.resource_type is not None:
        resource.resource_type = resource_in.resource_type
    if resource_in.capacity is not None:
        resource.capacity = resource_in.capacity

    await db.commit()
    await db.refresh(resource)
    return resource


@router.delete(
    "/resources/{resource_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a resource",
)
async def delete_resource(
    resource_id: str,
    db: AsyncSession = Depends(get_db),
    current_superuser: Superuser = Depends(get_current_superuser),
) -> None:
    """
    Delete a resource.
    """
    
    result = await db.execute(select(Resource).where(Resource.id == resource_id))
    resource = result.scalar_one_or_none()
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found.")
    
    await db.delete(resource)
    await db.commit()
