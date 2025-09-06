from redis.asyncio import Redis

from ..clients import RedisClient, CollectionClient
from ..persistence.setting import SettingDb
from ..persistence.user import UserDb
from ..services import *
from ..utils.db_helper import DatabaseHelper
from ..utils.rate_limiter import RateLimiter, RateLimit

from ..domain import Config


async def build_dependency():
    """Builds and initializes all service dependencies.
    
    This function:
    1. Loads configuration
    2. Initializes database connection
    3. Creates database instances
    4. Initializes Redis client
    5. Initializes all services
    6. Sets up rate limiting
    
    Raises:
        RuntimeError: If service initialization fails
        ConnectionError: If database or Redis connection fails
    """
    conf = Config.from_yaml()
    db_helper = DatabaseHelper(f"postgresql+asyncpg://{conf.postgres.user}:{conf.postgres.password}"
                               f"@{conf.postgres.host}:{conf.postgres.port}/{conf.postgres.db}")
    await db_helper.create_schema()
    user_db = UserDb(db_helper)
    setting_db = SettingDb(db_helper)
    collection_client = CollectionClient(f"http://{conf.collection.host}:{conf.collection.port}")
    redis = Redis(host=conf.redis.host,
                  port=conf.redis.port)
    redis_client = RedisClient(redis=redis)
    RateLimiter.initialize()
    AuthService.initialize(user_db=user_db,
                           redis_client=redis_client,
                           expire_access=conf.jwt.expire_access,
                           expire_refresh=conf.jwt.expire_refresh)
    UserService.initialize(setting_db=setting_db,
                           redis_client=redis_client)
    SimulationService.initialize(collection_client=collection_client,
                                 redis_client=redis_client,
                                 order_book_ttl=15)
    RateLimiter.get_instance().register_endpoint(func_name="simulate_dex_swap",
                                                 rate_limit=RateLimit(request_cnt=10, timeout=60))
    RateLimiter.get_instance().register_endpoint(func_name="simulate_cex_swap",
                                                 rate_limit=RateLimit(request_cnt=10, timeout=60))
