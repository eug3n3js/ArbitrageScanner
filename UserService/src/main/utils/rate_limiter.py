import asyncio
import inspect
from time import time

from ..exceptions import RateLimitException


class RateLimit:
    """Rate limit configuration.
    
    """
    def __init__(self, request_cnt: int, timeout: int):
        """Initializes rate limit configuration.
        
        Args:
            request_cnt (int): Maximum number of requests
            timeout (int): Time window in seconds
        """
        self._request_cnt = request_cnt
        self._timeout = timeout
        self._lock = asyncio.Lock()
        self._dict: dict[int, list[int, int]] = dict()

    async def check_timeout(self, user_id: int) -> bool:
        """Checks if user has exceeded rate limit.
        
        Args:
            user_id (int): User ID
            
        Returns:
            bool: True if rate limit not exceeded, False otherwise
        """
        async with self._lock:
            if not self._dict.get(user_id) or self._dict[user_id][1] + self._timeout < time():
                self._dict[user_id] = [1, int(time())]
                return True
            if self._dict[user_id][0] < self._request_cnt:
                self._dict[user_id][0] += 1
                return True
            return False


class RateLimiter:
    """Rate limiting service implementing singleton pattern.
    
    """
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(RateLimiter, cls).__new__(cls)
        return cls._instance

    @classmethod
    def initialize(cls):
        """Initializes RateLimiter singleton instance.
        
        Raises:
            RuntimeError: If service is already initialized
        """
        if cls._instance:
            raise RuntimeError("RateLimiter is already initialized. Use get_instance() to access it.")
        instance = cls.__new__(cls)
        instance.__init__()

    @classmethod
    def get_instance(cls) -> 'RateLimiter':
        """Gets singleton instance.
        
        Returns:
            RateLimiter: Singleton instance
            
        Raises:
            RuntimeError: If service is not initialized
        """
        if not cls._instance:
            raise RuntimeError("RateLimiter has not been initialized. Call initialize() first.")
        return cls._instance

    def __init__(self):
        """Initializes RateLimiter instance."""

        if not hasattr(self, '_initialized'):
            self.rate_limit_dict: dict[str, RateLimit] = dict()
            _initialized = True

    def register_endpoint(self, func_name: str, rate_limit: RateLimit):
        """Registers endpoint for rate limiting.
        
        Args:
            func_name (str): Function name to limit
            rate_limit (RateLimit): Rate limit configuration
        """
        self.rate_limit_dict[func_name] = rate_limit

    async def check_timeout(self, user_id: int, endpoint: str):
        """Checks if user has exceeded rate limit.
        
        Args:
            user_id (int): User ID
            endpoint (str): Endpoint name
            
        Raises:
            RateLimitException: If rate limit exceeded
        """
        caller_frame = inspect.currentframe().f_back
        caller_name = caller_frame.f_code.co_name
        if self.rate_limit_dict.get(caller_name):
            if not await self.rate_limit_dict[caller_name].check_timeout(user_id):
                raise RateLimitException(endpoint)
