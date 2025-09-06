from pydantic import BaseModel

from ..clients.cex_clients import *
from ..clients.dex_clients import *
from ..clients.blockchain_data_clients import *
from ..redis_client import RedisClient


class ManagerConfig(BaseModel):
    """
    Configuration for the data manager.
    
    Attributes:
        mexc_client (MexcClient): MEXC exchange client
        bitget_client (BitgetClient): Bitget exchange client
        kucoin_client (KucoinClient): KuCoin exchange client
        jupiter_client (JupiterClient): Jupiter DEX client
        odos_client (OdosClient): Odos DEX client
        dexscreener_client (DexscreenerClient): DexScreener client
        moralis_client (MoralisClient): Moralis blockchain data client
        redis_client (RedisClient): Redis client for caching
        update_prices_timeout (int): Timeout for price updates in seconds
        update_coins_timeout (int): Timeout for coin updates in seconds
    """
    mexc_client: MexcClient
    bitget_client: BitgetClient
    kucoin_client: KucoinClient
    jupiter_client: JupiterClient
    odos_client: OdosClient
    dexscreener_client: DexscreenerClient
    moralis_client: MoralisClient
    redis_client: RedisClient
    update_prices_timeout: int
    update_coins_timeout: int

    model_config = {
        "arbitrary_types_allowed": True
    }


class AppConfig(BaseModel):
    """
    Application server configuration.
    
    Attributes:
        host (str): Server host address
        port (int): Server port number
        workers (int): Number of worker processes
    """
    host: str
    port: int
    workers: int


class MexcConfig(BaseModel):
    """
    MEXC exchange configuration.
    
    Attributes:
        api_key (str): API key for authentication
        api_secret (str): API secret for authentication
        max_retry (int): Maximum number of retry attempts
        request_timeout (int): Request timeout in seconds
    """
    api_key: str
    api_secret: str
    max_retry: int
    request_timeout: int


class BitgetConfig(BaseModel):
    """
    Bitget exchange configuration.
    
    Attributes:
        max_retry (int): Maximum number of retry attempts
        request_timeout (int): Request timeout in seconds
    """
    max_retry: int
    request_timeout: int


class KucoinConfig(BaseModel):
    """
    KuCoin exchange configuration.
    
    Attributes:
        base_fee (float): Base trading fee
        max_retry (int): Maximum number of retry attempts
        request_timeout (int): Request timeout in seconds
    """
    base_fee: float
    max_retry: int
    request_timeout: int


class JupiterConfig(BaseModel):
    """
    Jupiter DEX configuration.
    
    Attributes:
        max_retry (int): Maximum number of retry attempts
        request_timeout (int): Request timeout in seconds
    """
    max_retry: int
    request_timeout: int


class OdosConfig(BaseModel):
    """
    Odos DEX configuration.
    
    Attributes:
        max_retry (int): Maximum number of retry attempts
        request_timeout (int): Request timeout in seconds
    """
    max_retry: int
    request_timeout: int


class MoralisConfig(BaseModel):
    """
    Moralis blockchain data service configuration.
    
    Attributes:
        api_key (str): API key for authentication
        max_retry (int): Maximum number of retry attempts
        request_timeout (int): Request timeout in seconds
    """
    api_key: str
    max_retry: int
    request_timeout: int


class DexscreenerConfig(BaseModel):
    """
    DexScreener configuration.
    
    Attributes:
        max_retry (int): Maximum number of retry attempts
        request_timeout (int): Request timeout in seconds
    """
    max_retry: int
    request_timeout: int


class RedisConfig(BaseModel):
    """
    Redis cache configuration.
    
    Attributes:
        host (str): Redis server host address
        port (int): Redis server port number
    """
    host: str
    port: int


class RawManagerConfig(BaseModel):
    """
    Raw configuration for all manager components.
    
    Attributes:
        mexc (MexcConfig): MEXC exchange configuration
        bitget (BitgetConfig): Bitget exchange configuration
        kucoin (KucoinConfig): KuCoin exchange configuration
        jupiter (JupiterConfig): Jupiter DEX configuration
        odos (OdosConfig): Odos DEX configuration
        moralis (MoralisConfig): Moralis configuration
        dexscreener (DexscreenerConfig): DexScreener configuration
        redis (RedisConfig): Redis configuration
        update_prices_timeout (int): Timeout for price updates in seconds
        update_coins_timeout (int): Timeout for coin updates in seconds
    """
    mexc: MexcConfig
    bitget: BitgetConfig
    kucoin: KucoinConfig
    jupiter: JupiterConfig
    odos: OdosConfig
    moralis: MoralisConfig
    dexscreener: DexscreenerConfig
    redis: RedisConfig
    update_prices_timeout: int
    update_coins_timeout: int


class RawAppConfig(BaseModel):
    """
    Raw application configuration.
    
    Attributes:
        app (AppConfig): Application server configuration
    """
    app: AppConfig





