# app/db/base.py
# This file imports the Base class and ALL models so that Alembic's env.py
# can find every SQLAlchemy table definition in one import.
# Every new model you create MUST be imported here, otherwise Alembic
# will not detect it during `alembic revision --autogenerate`.

from app.db.base_class import Base  # noqa: F401

# Import all models here
from app.models.company import Company  # noqa: F401  — must come before User (FK dependency)
from app.models.role import Role, Permission, role_permission  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.resource import Resource, ResourceType  # noqa: F401
from app.models.booking import Booking, BookingStatus  # noqa: F401
from app.models.food import FoodItem, FoodOrder, FoodOrderItem, OrderStatus  # noqa: F401
from app.models.superuser import Superuser  # noqa: F401
