import uuid
import enum
from typing import Optional
from sqlalchemy import String, Enum, Integer
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base_class import Base

class ResourceType(str, enum.Enum):
    MEETING_ROOM = "MEETING_ROOM"
    GAMES_TABLE = "GAMES_TABLE"

class Resource(Base):
    """
    Represents a physical asset using SQLAlchemy 2.0 typing.
    """
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String, nullable=False)
    
    resource_type: Mapped[ResourceType] = mapped_column(
        Enum(ResourceType, name="resourcetype_enum", create_type=False), nullable=False
    )
    
    capacity: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
