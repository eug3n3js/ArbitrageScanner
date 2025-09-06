from typing import Optional

from redis.asyncio import Redis
from ..domain import ArbitrageOpportunities, OnchainCoinData, Volume, UserSettings
import orjson


class RedisClient:
    """
    Client for interacting with Redis database.
    """
    def __init__(self, redis: Redis, stream_name: str = "opportunities", block_time: int = 1000):
        """
        Initializes the Redis client with connection and configuration parameters.
        
        Args:
            redis (Redis): Redis connection instance
            stream_name (str, optional): Name of the Redis stream for opportunities. Defaults to "opportunities"
            block_time (int, optional): Block time in milliseconds for stream reading. Defaults to 1000
        """
        self._client = redis
        self._stream_name = stream_name
        self._block_time = block_time

    async def wait_for_opportunities(self) -> list[ArbitrageOpportunities]:
        """
        Waits for and retrieves new arbitrage opportunities from Redis stream.
        
        Returns:
            list[ArbitrageOpportunities]: List of new arbitrage opportunities
            
        Note:
            This method blocks until new opportunities are available in the stream
            or until the block_time is reached.
        """
        opportunities: list[ArbitrageOpportunities] = list()
        while True:
            messages = await self._client.xread(
                streams={self._stream_name: "$"},
                count=1,
                block=self._block_time
            )
            if messages:
                break
        message_dict = messages[0][1][0][1]
        message_dict = {key.decode(): value.decode() for key, value in message_dict.items()}
        raw_data = orjson.loads(message_dict['data'])
        for data in raw_data:
            opportunities.append(ArbitrageOpportunities(**data))
        return opportunities

    async def save_onchain_stats(self, ca: str, network: str, stats: OnchainCoinData, ttl: int):
        """
        Saves onchain statistics to Redis with a specified TTL.
        
        Args:
            ca (str): Contract address
            network (str): Network identifier
            stats (OnchainCoinData): Onchain statistics to save
            ttl (int): Time-to-live in seconds
        """
        await self._client.set(name=f"{network}:{ca}:onchainData",
                               value=orjson.dumps(stats.model_dump(mode="json")))
        await self._client.expire(name=f"{network}:{ca}:onchainData",
                                  time=ttl)

    async def save_cex_volume(self, cex: str, coin: str, volume: Volume, ttl: int):
        """
        Saves CEX volume data to Redis with a specified TTL.
        
        Args:
            cex (str): Centralized exchange identifier
            coin (str): Coin symbol
            volume (Volume): Volume data to save
            ttl (int): Time-to-live in seconds
        """
        await self._client.set(name=f"{cex}:{coin}:volumeData",
                               value=orjson.dumps(volume.model_dump(mode="json")))
        await self._client.expire(name=f"{cex}:{coin}:volumeData",
                                  time=ttl)

    async def get_onchain_stats(self, ca: str, network: str) -> Optional[OnchainCoinData]:
        """
        Retrieves onchain statistics for a given contract address and network.
        
        Args:
            ca (str): Contract address
            network (str): Network identifier
            
        Returns:
            Optional[OnchainCoinData]: Onchain statistics if found, None otherwise
        """
        byte_data = await self._client.get(f"{network}:{ca}:onchainData")
        if byte_data:
            raw_data = orjson.loads(byte_data)
            return OnchainCoinData(**raw_data,)
        return None

    async def get_cex_volume(self, cex: str, coin: str) -> Optional[Volume]:
        """
        Retrieves CEX volume data for a given exchange and coin.
        
        Args:
            cex (str): Centralized exchange identifier
            coin (str): Coin symbol
            
        Returns:
            Optional[Volume]: Volume data if found, None otherwise
        """
        byte_data = await self._client.get(f"{cex}:{coin}:volumeData")
        if byte_data:
            raw_data = orjson.loads(byte_data)
            return Volume(**raw_data)
        return None

    async def update_setting_ttl(self, user_id: int, ttl: int):
        """
        Updates the TTL for user settings in Redis.
        
        Args:
            user_id (int): User identifier
            ttl (int): New time-to-live in seconds
        """
        byte_data = await self._client.get(f"{user_id}:setting")
        if byte_data:
            await self._client.expire(name=f"{user_id}:setting",
                                      time=ttl)

    async def get_user_setting(self, user_id: int) -> Optional[UserSettings]:
        """
        Retrieves user settings from Redis.
        
        Args:
            user_id (int): User identifier
            
        Returns:
            Optional[UserSettings]: User settings if found, None otherwise
        """
        byte_data = await self._client.get(f"{user_id}:setting")
        if byte_data:
            raw_data = orjson.loads(byte_data)
            return UserSettings(**raw_data)
        return None


