import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Optional

from aiohttp import ClientConnectionError, ServerTimeoutError, ClientSession

from ...exceptions.exceptions import *
from ...utils.rate_limiter import RateLimiter


class BaseClient(ABC):
    """
    Abstract base class for all API clients.
    
    This class provides common functionality for making HTTP requests with:
    - Rate limiting
    - Retry mechanism
    - Error handling
    - Request timeout
    

    """
    def __init__(self,
                 base_url: str,
                 max_retry: int,
                 request_timeout: int):
        """
        Initialize the base client.
        
        Args:
            base_url (str): Base URL for API requests
            max_retry (int): Maximum number of retry attempts
            request_timeout (int): Request timeout in seconds
        """
        self._max_retry = max_retry
        self._request_timeout = request_timeout
        self._base_url = base_url
        self._ratelimit_dict: dict[str, RateLimiter] = dict()
        self._session = ClientSession()
        self.logger = logging.getLogger(self.__class__.__name__)

    @abstractmethod
    def get_client_name(self) -> str:
        """
        Get the name of the client.
        
        Returns:
            str: Name of the client
        """
        pass

    def set_up_rate_limit(self, method_name: str, rate_limiter: RateLimiter):
        """
        Set up rate limiting for a specific endpoint.
        
        Args:
            method_name (str): Name of the endpoint
            rate_limiter (RateLimiter): Rate limiter instance
        """
        self._ratelimit_dict[method_name] = rate_limiter

    async def end_client(self):
        """
        Close the client session.
        """
        await self._session.close()

    async def _request(self,
                       endpoint: str,
                       method: str,
                       **kwargs):
        rate_limiter = self._get_rate_limiter(endpoint)
        if not rate_limiter:
            raise ConfigurationError(f"Configuration error")
        for attempt in range(self._max_retry):
            try:
                if not await rate_limiter.check():
                    raise RateLimitExceededError("Rate limit exceeded error")
                async with self._session.request(method, f"{self._base_url}{endpoint}", **kwargs) as response:
                    error_data = await response.text()
                    if response.status == 400:
                        raise BadRequestError(f"Bad request error: {error_data}")
                    elif response.status == 403:
                        await rate_limiter.ban_timeout()
                        raise RateLimitExceededError("Rate limit ban ip error")
                    elif response.status == 418:
                        await rate_limiter.ban_timeout()
                        raise RateLimitExceededError("Rate limit ban error")
                    elif response.status == 429:
                        await rate_limiter.force_rate_limit()
                        raise RateLimitExceededError("Rate limit exceeded error")
                    elif response.status >= 500:
                        raise ResponseError(f"Server side error: {error_data}")
                    response.raise_for_status()
                    return await response.json()
            except (ClientConnectionError, ServerTimeoutError) as e:
                raise ResponseError(f"Connection error: {str(e)}")
            except BadRequestError as e:
                if attempt < self._max_retry - 1:
                    await asyncio.sleep(self._request_timeout)
                    continue
                raise BadRequestError(e.message)
            except ResponseError as e:
                if attempt < self._max_retry - 1:
                    await asyncio.sleep(self._request_timeout)
                    continue
                raise ResponseError(e.message)
            except RateLimitExceededError as e:
                raise RateLimitExceededError(e.message)
            except Exception as e:
                raise ResponseError(f"Unexpected error: {e}")

    async def _inner_request(self, **kwargs):
        try:
            data = await self._request(**kwargs)
        except (RateLimitExceededError, BadRequestError, ResponseError, ConfigurationError) as e:
            self.logger.error(f"{self.get_client_name()}: \n"
                              f"KWARGS: {kwargs} \n"
                              f"Error: {str(e)} \n")
        else:
            return data
        return None

    async def _outer_request(self, **kwargs) -> Optional[dict]:
        try:
            data = await self._request(**kwargs)
        except (RateLimitExceededError, ResponseError, ConfigurationError) as e:
            self.logger.error(f"{self.get_client_name()}: \n"
                              f"KWARGS: {kwargs} \n"
                              f"Error: {str(e)} \n")
        except BadRequestError as e:
            raise BadRequestError(f"{self.get_client_name()}: {e.message}")
        else:
            return data
        return None

    def _get_rate_limiter(self, endpoint: str) -> Optional[RateLimiter]:
        if self._ratelimit_dict.get(endpoint):
            return self._ratelimit_dict.get(endpoint)
        else:
            for key in self._ratelimit_dict.keys():
                if endpoint[:len(key)] == key:
                    return self._ratelimit_dict.get(key)
            return None
