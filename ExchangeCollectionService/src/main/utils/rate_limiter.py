import asyncio
from time import time


class RateLimiter:
    """
    Rate limiter for controlling API request rates.
    
    This class implements a token bucket algorithm for rate limiting with the following features:
    - Maximum requests per time interval
    - Temporary ban on rate limit violations
    - Thread-safe request counting
    - Automatic reset of counters

    """
    def __init__(self,
                 max_requests: int,
                 time_interval: int,
                 ban_interval: int = 10):
        """
        Initialize the rate limiter.
        
        Args:
            max_requests (int): Maximum number of requests allowed in the time interval
            time_interval (int): Time interval in seconds for rate limiting
            ban_interval (int): Duration of ban in seconds when rate limit is exceeded
        """
        self._max_requests = max_requests
        self._time_interval = time_interval
        self._ban_interval = ban_interval
        self._ban_start_time = None
        self._start_time = None
        self._request_counter = 0
        self._lock = asyncio.Lock()

    async def check(self) -> bool:
        """
        Check if a new request is allowed.
        
        This method:
        1. Checks if the client is currently banned
        2. Resets counters if the time interval has passed
        3. Checks if the request limit has been reached
        4. Increments the request counter if allowed
        
        Returns:
            bool: True if the request is allowed, False otherwise

        """
        async with self._lock:
            current_time = time()
            if self._ban_start_time:
                if current_time - self._ban_start_time < self._ban_interval:
                    return False
                else:
                    self._ban_start_time = None
            if self._start_time is None or current_time - self._start_time > self._time_interval:
                self._start_time = current_time
                self._request_counter = 0
            if self._request_counter >= self._max_requests:
                return False
            self._request_counter += 1
            return True

    async def force_rate_limit(self):
        """
        Force the rate limiter to block all requests.
        
        This method sets the request counter to the maximum allowed value,
        effectively blocking all new requests until the time interval resets.
        
        """
        async with self._lock:
            self._request_counter = self._max_requests

    async def ban_timeout(self):
        """
        Ban the client for the specified ban interval.
        
        This method is called when a rate limit violation is detected.
        It sets the ban start time to the current time, which will block
        all requests until the ban interval has passed.
        
        """
        async with self._lock:
            self._ban_start_time = time()
