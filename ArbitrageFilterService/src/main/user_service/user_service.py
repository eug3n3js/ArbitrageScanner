import asyncio
from time import time

from fastapi import WebSocket, WebSocketDisconnect

from ..clients import RedisClient
from ..domain import UserSettings, ArbitrageOpportunities
from ..exceptions import UserAlreadyRegisteredException
from ..filtration_service import FiltrationService
from ..utils.auth_utils import get_payload_access_token


class UserService:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(UserService, cls).__new__(cls)
        return cls._instance

    def __init__(self,
                 redis_client: RedisClient,
                 filtration_service: FiltrationService):
        """
        Initializes the UserService singleton instance.
        
        Args:
            redis_client (RedisClient): Redis client for user data management
            filtration_service (FiltrationService): Service for filtering arbitrage opportunities
            
        Note:
            This method only initializes the instance if it hasn't been initialized before.
            Initializes:
            - _active_users dictionary for tracking user sessions
            - asyncio.Lock for thread-safe operations
            - Sets _initialized flag to prevent multiple initializations
        """
        if not hasattr(self, '_initialized'):
            self._active_users: dict[int, list[WebSocket, int]] = dict()
            self._lock = asyncio.Lock()
            self.redis_client = redis_client
            self.filtration_service = filtration_service
            self._initialized = True

    @classmethod
    def initialize(cls, redis_client: RedisClient, filtration_service: FiltrationService):
        """
        Initializes the UserService singleton instance.
        
        Args:
            redis_client (RedisClient): Redis client instance for data storage
            filtration_service (FiltrationService): Service for filtering arbitrage opportunities
            
        Raises:
            RuntimeError: If UserService is already initialized
        """
        if cls._instance:
            raise RuntimeError("UserService is already initialized. Use get_instance() to access it.")
        instance = cls.__new__(cls)
        instance.__init__(redis_client=redis_client,
                          filtration_service=filtration_service)

    @classmethod
    def get_instance(cls) -> 'UserService':
        """
        Returns the singleton instance of UserService.
        
        Returns:
            UserService: The singleton instance
            
        Raises:
            RuntimeError: If UserService has not been initialized
        """
        if not cls._instance:
            raise RuntimeError("UserService has not been initialized. Call initialize() first.")
        return cls._instance

    async def create_user_session(self,
                                  payload: dict,
                                  ws: WebSocket):
        """
        Creates a new user session with WebSocket connection.
        
        Args:
            payload (dict): User authentication payload containing:
                - sub: User identifier
                - exp: Session expiration timestamp
            ws (WebSocket): WebSocket connection instance
            
        Raises:
            UserAlreadyRegisteredException: If user is already registered
        """
        async with self._lock:
            if self._active_users.get(int(payload["sub"])):
                raise UserAlreadyRegisteredException()
            self._active_users[int(payload["sub"])] = [ws, payload["exp"]]

    async def update_user_session(self,
                                  token: str):
        """
        Updates an existing user session with a new token.
        
        Args:
            token (str): New authentication token
            
        Note:
            Updates the session expiration time and Redis TTL for user settings
        """
        payload = get_payload_access_token(bearer=token)
        async with self._lock:
            if self._active_users.get(int(payload["sub"])):
                self._active_users[int(payload["sub"])][1] = payload["exp"]
                await self.redis_client.update_setting_ttl(user_id=int(payload["sub"]),
                                                           ttl=int(payload["exp"] - time()))

    async def delete_user(self,
                          user_id: int):
        """
        Removes a user session from active users.
        
        Args:
            user_id (int): ID of the user to remove
        """
        async with self._lock:
            if self._active_users.get(user_id):
                self._active_users.pop(user_id)

    async def perform_arbitrage_sending(self):
        """
        Main loop for processing and sending arbitrage opportunities to connected users.
        
        This method:
        1. Waits for new opportunities from Redis
        2. Processes opportunities in batches
        3. Filters opportunities for each user based on their settings
        4. Sends filtered opportunities to users via WebSocket
        5. Handles expired sessions and invalid users
        
        Note:
            This method runs indefinitely and should be executed as a background task
        """
        update_step = 40
        upd_step = 20
        while True:
            opportunities_default = await self.redis_client.wait_for_opportunities()
            opportunities = opportunities_default[:min(update_step, len(opportunities_default))]
            async with self._lock:
                user_list = self._active_users.items()
            if len(opportunities_default) > update_step and len(user_list) > 0:
                update_step += upd_step
            user_to_delete: list[int] = list()
            for user, ws_data in user_list:
                ws, end_time = ws_data
                if end_time < time():
                    user_to_delete.append(user)
                    continue
                setting = await self.redis_client.get_user_setting(user)
                if not setting:
                    user_to_delete.append(user)
                    continue
                asyncio.create_task(self._proceed_arbitrage(ws=ws,
                                                            user_id=user,
                                                            opportunities=opportunities,
                                                            setting=setting))
            async with self._lock:
                for user in user_to_delete:
                    if self._active_users.get(user):
                        await self._active_users[user][0].close(code=1002)
                        self._active_users.pop(user)

    async def _proceed_arbitrage(self,
                                 ws: WebSocket,
                                 user_id: int,
                                 opportunities: list[ArbitrageOpportunities],
                                 setting: UserSettings):
        filtered_opportunities = await self.filtration_service.filter_opportunities(opportunities=opportunities,
                                                                                    user_setting=setting)
        try:
            await ws.send_json(filtered_opportunities)
        except (WebSocketDisconnect, RuntimeError):
            await self.delete_user(user_id)
