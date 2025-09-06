from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class for all database models.
    
    This class provides a common base for all database models.
    
    Attributes:
        id (Mapped[int]): Primary key column    
    """
    __abstract__ = True

    id: Mapped[int] = mapped_column(primary_key=True)
