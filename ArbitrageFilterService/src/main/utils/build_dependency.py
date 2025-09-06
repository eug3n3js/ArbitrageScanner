from redis.asyncio import Redis

from ..clients import RedisClient, CollectionClient
from ..domain import Config
from ..filtration_service import FiltrationService
from ..user_service import UserService


async def build_dependency():
    """
    Builds and initializes all service dependencies.
    
    This function:
    1. Loads configuration from YAML file
    2. Creates Redis client with configured connection
    3. Creates Collection client with configured connection
    4. Initializes Filtration service with both clients
    5. Initializes UserService singleton with required dependencies
    """
    conf = Config.from_yaml()
    redis = Redis(host=conf.redis.host, port=conf.redis.port)
    redis_client = RedisClient(redis)
    collection_client = CollectionClient(base_url=f"http://{conf.collection.host}:{conf.collection.port}")
    filtration_service = FiltrationService(redis_client=redis_client,
                                           collection_client=collection_client)
    UserService.initialize(redis_client=redis_client,
                           filtration_service=filtration_service)
