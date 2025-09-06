from pathlib import Path

import yaml
from redis.asyncio import Redis

from ..clients.cex_clients import *
from ..clients.dex_clients import *
from ..clients.blockchain_data_clients import *
from ..domain.config import RawManagerConfig, ManagerConfig, AppConfig, RawAppConfig
from ..redis_client import RedisClient
from ..utils.rate_limiter import RateLimiter


async def build_dependencies(file_path: str) -> ManagerConfig:
    """
    Build and configure all application dependencies from the configuration file.
    
    This function:
    1. Reads the YAML configuration file
    2. Initializes all required clients (CEX, DEX, blockchain data)
    3. Configures rate limits for each client's endpoints
    4. Sets up Redis client
    5. Returns a complete ManagerConfig object
    
    Args:
        file_path (str): Path to the configuration YAML file relative to the project root
        
    Returns:
        ManagerConfig: Complete configuration object with all initialized clients and settings
        
    """
    current_file = Path(__file__).resolve()
    main_dir = current_file.parent.parent.parent.parent

    with open(main_dir / file_path, "r") as file:
        config_dict = yaml.safe_load(file)
        conf = RawManagerConfig(**config_dict)
    mexc = MexcClient(api_key=conf.mexc.api_key,
                      api_secret=conf.mexc.api_secret,
                      max_retry=conf.mexc.max_retry,
                      request_timeout=conf.mexc.request_timeout)
    mexc.set_up_rate_limit(method_name="/api/v3/time",
                           rate_limiter=RateLimiter(max_requests=500, time_interval=10))
    mexc.set_up_rate_limit(method_name="/api/v3/capital/config/getall",
                           rate_limiter=RateLimiter(max_requests=50, time_interval=10))
    mexc.set_up_rate_limit(method_name="/api/v3/exchangeInfo",
                           rate_limiter=RateLimiter(max_requests=50, time_interval=10))
    mexc.set_up_rate_limit(method_name="/api/v3/ticker/price",
                           rate_limiter=RateLimiter(max_requests=50, time_interval=10))
    mexc.set_up_rate_limit(method_name="/api/v3/klines",
                           rate_limiter=RateLimiter(max_requests=50, time_interval=10))
    mexc.set_up_rate_limit(method_name="/api/v3/depth",
                           rate_limiter=RateLimiter(max_requests=50, time_interval=10))
    bitget = BitgetClient(max_retry=conf.bitget.max_retry,
                          request_timeout=conf.bitget.request_timeout)
    bitget.set_up_rate_limit(method_name="/api/v2/spot/public/coins",
                             rate_limiter=RateLimiter(max_requests=2, time_interval=1))
    bitget.set_up_rate_limit(method_name="/api/v2/spot/public/symbols",
                             rate_limiter=RateLimiter(max_requests=2, time_interval=1))
    bitget.set_up_rate_limit(method_name="/api/v2/spot/market/tickers",
                             rate_limiter=RateLimiter(max_requests=2, time_interval=1))
    bitget.set_up_rate_limit(method_name="/api/v2/spot/market/candles",
                             rate_limiter=RateLimiter(max_requests=5, time_interval=1))
    bitget.set_up_rate_limit(method_name="/api/v2/spot/market/orderbook",
                             rate_limiter=RateLimiter(max_requests=5, time_interval=1))
    kucoin = KucoinClient(max_retry=conf.kucoin.max_retry,
                          request_timeout=conf.kucoin.request_timeout,
                          base_fee=conf.kucoin.base_fee)
    kucoin.set_up_rate_limit(method_name="/api/v2/symbols",
                             rate_limiter=RateLimiter(max_requests=15, time_interval=30))
    kucoin.set_up_rate_limit(method_name="/api/v3/currencies",
                             rate_limiter=RateLimiter(max_requests=10, time_interval=30))
    kucoin.set_up_rate_limit(method_name="/api/v1/market/allTickers",
                             rate_limiter=RateLimiter(max_requests=30, time_interval=30))
    kucoin.set_up_rate_limit(method_name="/api/v1/market/candles",
                             rate_limiter=RateLimiter(max_requests=100, time_interval=30))
    kucoin.set_up_rate_limit(method_name="/api/v1/timestamp",
                             rate_limiter=RateLimiter(max_requests=300, time_interval=30))
    kucoin.set_up_rate_limit(method_name="/api/v1/market/orderbook/level2_100",
                             rate_limiter=RateLimiter(max_requests=50, time_interval=30))
    jupiter = JupiterClient(max_retry=conf.jupiter.max_retry,
                            request_timeout=conf.jupiter.request_timeout)
    jupiter.set_up_rate_limit(method_name="/price/v2",
                              rate_limiter=RateLimiter(max_requests=60, time_interval=60))
    simulation_ratelimit = RateLimiter(max_requests=60, time_interval=60)
    jupiter.set_up_rate_limit(method_name="/swap/v1/quote",
                              rate_limiter=simulation_ratelimit)
    jupiter.set_up_rate_limit(method_name="/swap/v1/swap",
                              rate_limiter=simulation_ratelimit)
    odos = OdosClient(max_retry=conf.odos.max_retry,
                      request_timeout=conf.odos.request_timeout)
    odos_ratelimiter = RateLimiter(max_requests=700, time_interval=300)
    odos.set_up_rate_limit(method_name="/pricing/token/",
                           rate_limiter=odos_ratelimiter)
    odos.set_up_rate_limit(method_name="/sor/quote/v2",
                           rate_limiter=odos_ratelimiter)
    moralis = MoralisClient(api_key=conf.moralis.api_key,
                            max_retry=conf.moralis.max_retry,
                            request_timeout=conf.moralis.request_timeout)
    moralis_ratelimiter = RateLimiter(max_requests=5000,
                                      time_interval=86400)
    moralis.erc_client.set_up_rate_limit(method_name="/api/v2.2/erc20/metadata",
                                         rate_limiter=moralis_ratelimiter)
    moralis.sol_client.set_up_rate_limit(method_name="/token/mainnet/",
                                         rate_limiter=moralis_ratelimiter)
    dexscreener = DexscreenerClient(max_retry=conf.dexscreener.max_retry,
                                    request_timeout=conf.dexscreener.request_timeout)
    dexscreener.set_up_rate_limit(method_name="/token-pairs/v1/",
                                  rate_limiter=RateLimiter(max_requests=300, time_interval=60))
    redis = RedisClient(Redis(host=conf.redis.host,
                              port=conf.redis.port))
    manager_config = ManagerConfig(mexc_client=mexc,
                                   bitget_client=bitget,
                                   kucoin_client=kucoin,
                                   jupiter_client=jupiter,
                                   odos_client=odos,
                                   dexscreener_client=dexscreener,
                                   moralis_client=moralis,
                                   redis_client=redis,
                                   update_prices_timeout=conf.update_prices_timeout,
                                   update_coins_timeout=conf.update_coins_timeout)
    return manager_config


def read_app_config(file_path: str) -> AppConfig:
    """
    Read application configuration from a YAML file.
    
    This function reads the application-specific configuration settings
    from a YAML file and returns them as an AppConfig object.
    
    Args:
        file_path (str): Path to the configuration YAML file relative to the project root
        
    Returns:
        AppConfig: Application configuration object containing all app-specific settings
        
    """
    current_file = Path(__file__).resolve()
    main_dir = current_file.parent.parent.parent.parent
    with open(main_dir / file_path, "r") as file:
        config_dict = yaml.safe_load(file)
        conf = RawAppConfig(**config_dict)
        return conf.app
