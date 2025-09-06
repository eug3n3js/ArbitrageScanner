import orjson
from redis.asyncio import Redis

from ..domain.coin import ChainCoin
from ..enums import ActionEnum


class RedisClient:
    """
    Client for interacting with Redis.
    
    This class provides methods for:
    - Storing coin information
    - Updating price data
    - Managing cache expiration
    - Notifying about data updates
    
    """
    def __init__(self, client: Redis):
        """
        Initialize the Redis client.
        
        Args:
            client (Redis): Redis client instance
        """
        self._client = client

    async def set_coin_list(self,
                            coin_list: list[ChainCoin],
                            ttl: int):
        """
        Store a list of coins in Redis.
        
        Args:
            coin_list (list[ChainCoin]): List of coins to store
            ttl (int): Time to live in seconds
            
        Note:
            This method also notifies about the update using Redis streams.
        """
        byte_data = orjson.dumps([coin.model_dump(mode="json") for coin in coin_list])
        await self._client.set('COINS', byte_data)
        await self._client.expire(f'COINS', ttl)
        await self._client.xadd("notifier", {'msg': orjson.dumps(ActionEnum.UPDATE_COINS.value)})

    async def update_prices(self,
                            exchange_dict: dict[str, dict],
                            ttl: int):
        """
        Update price data for multiple exchanges.
        
        Args:
            exchange_dict (dict[str, dict]): Dictionary mapping exchange names to their price data
            ttl (int): Time to live in seconds
            
        Note:
            This method also notifies about the update using Redis streams.
        """
        for exchange_name, exchange_prices in exchange_dict.items():
            await self._client.set(f'{exchange_name}', orjson.dumps(exchange_prices))
            await self._client.expire(f'{exchange_name}', ttl)
        await self._client.xadd("notifier", {'msg': orjson.dumps(ActionEnum.UPDATE_PRICES.value)})
