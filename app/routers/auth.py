"""
app/routers/auth.py

Four separate authentication endpoints:

  POST /auth/company/register  — any company can self-register
  POST /auth/company/login     — company login → JWT (type=company)
  POST /auth/user/register     — company adds a user; requires a valid Company JWT
  POST /auth/user/login        — user login → JWT (type=user, company_id=...)
"""

from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import Any

from app.core.security import get_password_hash, verify_password, create_access_token
from app.core.config import settings
from app.db.session import get_db
from app.models.company import Company
from app.models.user import User
from app.models.role import Role, Permission
from app.schemas.company import CompanyCreate, CompanyResponse
from app.schemas.user import UserCreate, UserResponse
from app.schemas.token import Token
from app.api.deps import get_current_company, get_current_tech_company

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ---------------------------------------------------------------------------
# Company endpoints
# ---------------------------------------------------------------------------

@router.post(
    "/company/register",
    response_model=CompanyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new company (tenant)",
)
async def register_company(
    company_in: CompanyCreate,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """
    Open registration — any company can create an account.
    The company email must be unique across all companies.
    """
    result = await db.execute(select(Company).where(Company.email == company_in.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A company with this email already exists.",
        )

    company = Company(
        name=company_in.name,
        email=company_in.email,
        hashed_password=get_password_hash(company_in.password),
        tenant_type=company_in.tenant_type.upper(),
        approval_status="PENDING",
        is_active=False
    )
    db.add(company)
    await db.commit()
    await db.refresh(company)

    # Seed Permissions if they don't exist
    perm_names = ["order_food", "book_games_table", "book_meeting_room", "manage_menu"]
    perms = {}
    for pname in perm_names:
        result_p = await db.execute(select(Permission).where(Permission.name == pname))
        perm = result_p.scalar_one_or_none()
        if not perm:
            perm = Permission(name=pname)
            db.add(perm)
            await db.commit()
            await db.refresh(perm)
        perms[pname] = perm

    # Seed Default Roles for the new company
    if company.tenant_type == "RESTAURANT":
        pass # Restaurants do not manage employees, so they have no roles.
    elif company.tenant_type == "COMPANY":
        role_employee = Role(name="Employee", company_id=company.id)
        role_employee.permissions.extend([perms["order_food"], perms["book_games_table"]])
        
        role_manager = Role(name="Manager", company_id=company.id)
        role_manager.permissions.extend([perms["order_food"], perms["book_games_table"], perms["book_meeting_room"]])
        
        role_hr = Role(name="HR", company_id=company.id)
        role_hr.permissions.extend([perms["order_food"], perms["book_games_table"], perms["book_meeting_room"]])

        db.add_all([role_employee, role_manager, role_hr])

    await db.commit()

    return company


@router.post(
    "/company/login",
    response_model=Token,
    summary="Company login — returns a company-scoped JWT",
)
async def login_company(
    db: AsyncSession = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends(),
) -> Any:
    """
    Authenticate a company by email + password.
    Returns a JWT with type='company' embedded in the payload.
    """
    result = await db.execute(select(Company).where(Company.email == form_data.username))
    company = result.scalar_one_or_none()

    if not company or not verify_password(form_data.password, company.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password.",
        )
    if not company.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive company account.")

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return {
        "access_token": create_access_token(
            subject=company.id,
            expires_delta=access_token_expires,
            extra_claims={"type": "company", "tenant_type": company.tenant_type},
        ),
        "token_type": "bearer",
    }


@router.post(
    "/user/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user under the authenticated company",
)
async def register_user(
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_company: Company = Depends(get_current_tech_company),
) -> Any:
    """
    Protected — requires a valid Company JWT.
    Creates a user (employee) scoped to that company.
    The user's company_id is pulled from the Company token, NOT the request body.
    """
    result = await db.execute(select(User).where(User.email == user_in.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email already exists.",
        )

    # Validate role belongs to the same company
    result_role = await db.execute(select(Role).where(Role.id == user_in.role_id, Role.company_id == current_company.id))
    role = result_role.scalar_one_or_none()
    if not role:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid role selected.",
        )

    user = User(
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        company_id=current_company.id,  # injected from the Company JWT
        role_id=user_in.role_id,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.post(
    "/user/login",
    response_model=Token,
    summary="User login — returns a user-scoped JWT",
)
async def login_user(
    db: AsyncSession = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends(),
) -> Any:
    """
    Authenticate a user by email + password.
    Returns a JWT with type='user' and company_id embedded in the payload.
    """
    result = await db.execute(select(User).where(User.email == form_data.username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password.",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user account.")

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    # Extract role and permissions if available
    role_name = user.role.name if user.role else None
    permissions = [p.name for p in user.role.permissions] if user.role else []
    
    return {
        "access_token": create_access_token(
            subject=user.id,
            expires_delta=access_token_expires,
            extra_claims={
                "type": "user", 
                "company_id": user.company_id,
                "role": role_name,
                "permissions": permissions
            },
        ),
        "token_type": "bearer",
    }


@router.post(
    "/superuser/login",
    response_model=Token,
    summary="Superuser login — returns a superuser-scoped JWT",
)
async def login_superuser(
    db: AsyncSession = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends(),
) -> Any:
    """
    Authenticate a superuser by email + password.
    Returns a JWT with type='superuser' embedded in the payload.
    """
    from app.models.superuser import Superuser

    result = await db.execute(select(Superuser).where(Superuser.email == form_data.username))
    superuser = result.scalar_one_or_none()

    if not superuser or not verify_password(form_data.password, superuser.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password.",
        )
    if not superuser.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive superuser account.")

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return {
        "access_token": create_access_token(
            subject=superuser.id,
            expires_delta=access_token_expires,
            extra_claims={"type": "superuser"},
        ),
        "token_type": "bearer",
    }
