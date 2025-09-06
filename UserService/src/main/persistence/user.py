from typing import Optional

from sqlalchemy import select, Result
from sqlalchemy.exc import IntegrityError

from ..dto.user import UserRegister
from ..domain.user import User
from ..exceptions import UserAlreadyExistsException
from ..utils.db_helper import DatabaseHelper
from ..utils.helpers import db_connection_error_handler


class UserDb:
    """User database operations.
    
    Handles all database operations related to users.
    
    Attributes:
        db_helper (DatabaseHelper): Database helper instance
    """
    def __init__(self,
                 db_helper: DatabaseHelper):
        """Initializes UserDb.
        
        Args:
            db_helper (DatabaseHelper): Database helper instance
        """
        self.db_helper = db_helper

    @db_connection_error_handler
    async def create_user(self, user: UserRegister) -> User:
        """Creates new user.
        
        Args:
            user (UserRegister): User data
            
        Returns:
            User: Created user
            
        Raises:
            IntegrityError: If username already exists
        """
        async for session in self.db_helper.session_dependency():
            try:
                user = User(**user.model_dump())
                session.add(user)
                await session.commit()
                await session.refresh(user)
                return user
            except IntegrityError:
                raise UserAlreadyExistsException("User with this credentials already exists")

    @db_connection_error_handler
    async def get_user_by_username(self, username: str) -> Optional[User]:
        """Gets user by username.
        
        Args:
            username (str): Username to search for
            
        Returns:
            Optional[User]: User if found, None otherwise
        """
        async for session in self.db_helper.session_dependency():
            stmt = select(User).where(User.username == username)
            result: Result = await session.execute(stmt)
            return result.scalar_one_or_none()
