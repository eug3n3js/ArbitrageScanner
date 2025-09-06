from time import time
from uuid import uuid1

from ..clients.redis import RedisClient
from ..dto.token import TokenInfo
from ..persistence.user import UserDb
from ..dto.user import UserLogin, UserRegister
from ..utils.jwt_utils import encode_jwt
from ..utils.password_utils import check_password, hash_password
from ..exceptions import *


class AuthService:
    """Authentication service implementing singleton pattern.
    
    Handles user authentication, token generation and validation.
    
    """
    _instance = None

    ACCESS_TYPE = "access"
    REFRESH_TYPE = "refresh"

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(AuthService, cls).__new__(cls)
        return cls._instance

    def __init__(self,
                 user_db: UserDb,
                 redis_client: RedisClient):
        """Initializes AuthService instance.
        
        Args:
            user_db (UserDb): User database instance
            redis_client (RedisClient): Redis client instance
        """
        if not hasattr(self, '_initialized'):
            self.user_db = user_db
            self.redis_client = redis_client
            self.expire_jwt = 15
            self.expire_refresh = 48
            self._initialized = True

    @classmethod
    def initialize(cls,
                   user_db: UserDb,
                   redis_client: RedisClient,
                   expire_access: int,
                   expire_refresh: int):
        """Initializes AuthService singleton instance.
        
        Args:
            user_db (UserDb): User database instance
            redis_client (RedisClient): Redis client instance
            expire_access (int): Access token expiration time
            expire_refresh (int): Refresh token expiration time
            
        Raises:
            RuntimeError: If service is already initialized
        """

        if cls._instance:
            raise RuntimeError("AuthService is already initialized. Use get_instance() to access it.")
        instance = cls.__new__(cls)
        instance.__init__(user_db=user_db,
                          redis_client=redis_client)
        instance.expire_refresh = expire_refresh
        instance.expire_jwt = expire_access

    @classmethod
    def get_instance(cls) -> 'AuthService':
        """Gets singleton instance.
        
        Returns:
            AuthService: Singleton instance
            
        Raises:
            RuntimeError: If service is not initialized
        """
        if not cls._instance:
            raise RuntimeError("AuthService has not been initialized. Call initialize() first.")
        return cls._instance

    async def login(self, user_in: UserLogin) -> TokenInfo:
        """Authenticates user and generates tokens.
        
        Args:
            user_in (UserLogin): User credentials
            
        Returns:
            TokenInfo: Generated access and refresh tokens
            
        Raises:
            UserDoesNotExistsException: If user not found
            InvalidPasswordException: If password is incorrect
        """
        user = await self.user_db.get_user_by_username(user_in.username)
        if not user:
            raise UserDoesNotExistsException("User with this credentials does not exists")
        if not check_password(user_in.password, user.hashed_password):
            raise InvalidPasswordException("Invalid Password")
        access_token = self._generate_access_token(user.id)
        uuid = uuid1().hex
        refresh_token = self._generate_refresh_token(user_id=user.id,
                                                     uuid=uuid)
        await self.redis_client.save_refresh(user_id=user.id,
                                             token_id=uuid)
        return TokenInfo(access_token=access_token,
                         refresh_token=refresh_token)

    async def logout(self, payload: dict):
        """Invalidates user's refresh token.
        
        Args:
            payload (dict): JWT token payload
            
        Raises:
            InvalidTokenException: If refresh token is invalid
        """
        uuid = await self.redis_client.get_refresh_by_id(payload["sub"])
        if uuid != payload["jti"]:
            raise InvalidTokenException("Invalid refresh token")
        await self.redis_client.delete_refresh(int(payload["sub"]))

    async def register(self, user_in: UserLogin) -> TokenInfo:
        """Registers new user and generates initial tokens.
        
        Args:
            user_in (UserLogin): New user credentials
            
        Returns:
            TokenInfo: Generated access and refresh tokens
        """
        user_create = UserRegister(username=user_in.username, hashed_password=hash_password(user_in.password))
        user = await self.user_db.create_user(user_create)
        access_token = self._generate_access_token(user.id)
        uuid = uuid1().hex
        refresh_token = self._generate_refresh_token(user_id=user.id,
                                                     uuid=uuid)
        await self.redis_client.save_refresh(user_id=user.id,
                                             token_id=uuid)
        return TokenInfo(access_token=access_token,
                         refresh_token=refresh_token)

    async def refresh(self, payload: dict) -> TokenInfo:
        """Refreshes access token using refresh token.
        
        Args:
            payload (dict): Refresh token payload
            
        Returns:
            TokenInfo: New access token
            
        Raises:
            InvalidTokenException: If refresh token is invalid
        """
        uuid = await self.redis_client.get_refresh_by_id(payload["sub"])
        if uuid != payload["jti"]:
            raise InvalidTokenException("Invalid refresh token")
        return TokenInfo(access_token=self._generate_access_token(payload["sub"]))

    def _generate_access_token(self, user_id: str) -> str:
        jwt_payload = dict()
        jwt_payload["sub"] = str(user_id)
        jwt_payload["exp"] = int(time()) + self.expire_jwt * 60
        jwt_payload["type"] = self.ACCESS_TYPE
        return encode_jwt(payload=jwt_payload)

    def _generate_refresh_token(self, user_id: str, uuid: str) -> str:
        jwt_payload = dict()
        jwt_payload["jti"] = uuid
        jwt_payload["sub"] = str(user_id)
        jwt_payload["exp"] = int(time()) + self.expire_refresh * 60 * 60
        jwt_payload["type"] = self.REFRESH_TYPE
        return encode_jwt(payload=jwt_payload)
