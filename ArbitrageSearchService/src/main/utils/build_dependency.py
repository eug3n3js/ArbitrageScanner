from redis.asyncio import Redis

from ..redis_client import RedisClient
from ..search_engine import SearchEngine
from ..domain.config import Config


def build_dependency() -> SearchEngine:
    """
    Builds and configures the main search engine with its dependencies.
    
    This function:
    1. Loads configuration from YAML
    2. Initializes Redis connection
    3. Creates Redis client
    4. Creates and returns SearchEngine instance
    
    Returns:
        SearchEngine: Configured search engine instance
    """
    conf = Config.from_yaml()
    redis = Redis(host=conf.redis.host, port=conf.redis.port)
    redis_client = RedisClient(redis)
    return SearchEngine(redis_client, conf.arbitrage_threshold)
