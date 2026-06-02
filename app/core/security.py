from datetime import datetime, timedelta, timezone
from typing import Any, Union
from passlib.context import CryptContext
import jwt
from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ALGORITHM = "HS256"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(
    subject: Union[str, Any],
    expires_delta: timedelta = None,
    extra_claims: dict = None,
) -> str:
    """
    Create a signed JWT.

    Args:
        subject:      The primary subject (user ID or company ID).
        expires_delta: Optional custom expiry window.
        extra_claims: Additional key/value pairs to embed in the token
                      (e.g. {"type": "company"} or {"type": "user", "company_id": "..."}).
    """
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )

    to_encode: dict = {"exp": expire, "sub": str(subject)}

    if extra_claims:
        to_encode.update(extra_claims)

    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt
