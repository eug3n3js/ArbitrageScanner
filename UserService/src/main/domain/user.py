from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from ..domain.base import Base


class User(Base):
    """User model.
    
    This class defines the User model.
    
    Attributes:
        username (str): The username of the user    
        hashed_password (bytes): The hashed password of the user
    """
    __tablename__ = "users"
    username: Mapped[str] = mapped_column(String(20), unique=True)
    hashed_password: Mapped[bytes]


