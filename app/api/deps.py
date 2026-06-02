#FastAPI reusable dependency functions for authentication.

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
import jwt
from typing import Callable, Any

from app.core.config import settings
from app.core.security import ALGORITHM
from app.db.session import get_db
from app.models.user import User
from app.models.company import Company

from app.models.superuser import Superuser

# Two separate bearer schemes so Swagger UI shows them distinctly
oauth2_user_scheme = OAuth2PasswordBearer(tokenUrl="/auth/user/login")
oauth2_company_scheme = OAuth2PasswordBearer(tokenUrl="/auth/company/login")
oauth2_superuser_scheme = OAuth2PasswordBearer(tokenUrl="/auth/superuser/login")


async def get_current_user(
    token: str = Depends(oauth2_user_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Decode a user JWT, verify type == 'user', return the User row.
    Raises 401 on any failure.
    """

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate user credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        token_type: str = payload.get("type")

        if user_id is None or token_type != "user":
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user")

    return user


async def get_current_company(
    token: str = Depends(oauth2_company_scheme),
    db: AsyncSession = Depends(get_db),
) -> Company:
    """
    Decode a company JWT, verify type == 'company', return the Company row.
    Raises 401 on any failure.
    """

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate company credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        company_id: str = payload.get("sub")
        token_type: str = payload.get("type")

        if company_id is None or token_type != "company":
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception

    result = await db.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one_or_none()

    if company is None:
        raise credentials_exception
    if not company.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive company")

    return company

async def get_current_tech_company(
    company: Company = Depends(get_current_company),
) -> Company:
    """
    Ensures the authenticated company is a standard tech company.
    """

    if company.tenant_type != "COMPANY":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Requires tech company privileges")
    return company

async def get_current_restaurant(
    company: Company = Depends(get_current_company),
) -> Company:
    """
    Ensures the authenticated company is a restaurant.
    """

    if company.tenant_type != "RESTAURANT":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Requires restaurant privileges")
    return company


async def get_current_superuser(
    token: str = Depends(oauth2_superuser_scheme),
    db: AsyncSession = Depends(get_db),
) -> Superuser:
    """
    Decode a superuser JWT, verify type == 'superuser', return the Superuser row.
    Raises 401 on any failure.
    """
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate superuser credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        superuser_id: str = payload.get("sub")
        token_type: str = payload.get("type")

        if superuser_id is None or token_type != "superuser":
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception

    result = await db.execute(select(Superuser).where(Superuser.id == superuser_id))
    superuser = result.scalar_one_or_none()

    if superuser is None:
        raise credentials_exception
    if not superuser.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive superuser")

    return superuser


def require_permission(permission_name: str) -> Callable[[User], User]:
    """
    Dependency factory to check if the current user has a specific permission.
    """

    def permission_checker(current_user: User = Depends(get_current_user)) -> User:
        if not current_user.role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, 
                detail="User has no assigned role"
            )
        
        has_perm = any(p.name == permission_name for p in current_user.role.permissions)
        if not has_perm:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, 
                detail=f"Not enough permissions. Requires: {permission_name}"
            )
        return current_user
        
    return permission_checker

