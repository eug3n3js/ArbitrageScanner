from typing import Optional
from redis.asyncio import Redis
from orjson import dumps, loads

from ..dto import OrderBook, SettingBase


class RedisClient:
    """Redis client.
    
    This class defines the Redis client.
    
    Attributes:
        redis (Redis): The Redis client
        ttl (int): The TTL for the Redis client (default: 48 hours)
    """
    def __init__(self, redis: Redis, ttl: int = 48):
        """Initialize the Redis client.
        
        Args:
            redis (Redis): The Redis client
            ttl (int): The TTL for the Redis client (default: 48 hours)
        """
        self.redis = redis
        self.ttl = ttl

    async def save_refresh(self, user_id: int, token_id: str):
        """Save the refresh token.
        
        Args:
            user_id (int): The user ID
            token_id (str): The token ID
        """
        await self.redis.set(name=f"{str(user_id)}:refresh",
                             value=token_id)
        await self.redis.expire(name=f"{str(user_id)}:refresh",
                                time=int(self.ttl * 60 * 60))

    async def save_setting(self, setting: SettingBase, user_id: int, ttl: int):
        """Save the setting.
        
        Args:
            setting (SettingBase): The setting
            user_id (int): The user ID
            ttl (int): The TTL for the setting
        """
        await self.redis.set(name=f"{str(user_id)}:setting",
                             value=dumps(setting.model_dump()))
        await self.redis.expire(name=f"{str(user_id)}:setting",
                                time=ttl)

    async def save_orderbook(self, orderbook: OrderBook, cex: str, coin: str, ttl: int):
        """Save the orderbook.

        Args:
            orderbook (OrderBook): The orderbook
            cex (str): The CEX
            coin (str): The coin
            ttl (int): The TTL for the orderbook
        """
        await self.redis.set(name=f"{cex}:{coin}:orderbook",
                             value=dumps(orderbook.model_dump()))
        await self.redis.expire(name=f"{cex}:{coin}:orderbook",
                                time=ttl)

    async def get_orderbook(self, cex: str, coin: str) -> Optional[OrderBook]:
        """Get the orderbook.

        Args:
            cex (str): The CEX
            coin (str): The coin
            
        Returns:
            Optional[OrderBook]: The orderbook
        """
        order_book = await self.redis.get(name=f"{cex}:{coin}:orderbook")
        if order_book:
            raw_data = loads(order_book)
            return OrderBook(**raw_data)
        return None

    async def delete_refresh(self, user_id: int):
        """Delete the refresh token.

        Args:
            user_id (int): The user ID
        """
        await self.redis.delete(f"{str(user_id)}:refresh")

    async def get_refresh_by_id(self, user_id: int) -> Optional[str]:
        """Get the refresh token by user ID.

        Args:
            user_id (int): The user ID
            
        Returns:
            Optional[str]: The refresh token
        """
        uuid = await self.redis.get(f"{str(user_id)}:refresh")
        if uuid:
            return uuid.decode()
        return None
