from sqlalchemy.orm import DeclarativeBase, declared_attr

class Base(DeclarativeBase):
    """
    Modern SQLAlchemy 2.0 DeclarativeBase.
    This replaces the old `declarative_base()` function and allows 
    flawless integration with Python type checkers and `Mapped` columns.
    """
    @declared_attr.directive
    def __tablename__(cls) -> str:
        # Convert ClassName to classname for the table name
        return cls.__name__.lower()
