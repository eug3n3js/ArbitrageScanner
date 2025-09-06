import asyncio

from time import time

from ..clients.cex_clients import *
from ..clients.dex_clients import *
from ..clients.blockchain_data_clients import *
from ..redis_client import RedisClient
from ..domain.coin import ChainCoin
from ..domain.response_dto import VolumeResponse, OnchainCoinDataResponse, SwapSimulationResponse, \
    OrderBookResponse
from ..domain.request_dto import CexDataInput, OnchainDataInput, SwapSimulationInput
from ..domain.config import ManagerConfig
from ..enums import CentralizedExchangeEnum, ChainEnum, DecentralizedExchangeEnum, SideEnum


class DataManager:
    """
    Singleton class for managing cryptocurrency data collection and processing.
    
    This class provides functionality for:
    - Continuous price collection from CEX and DEX exchanges
    - Managing client connections and data retrieval
    - Handling coin lists and price updates
    - Processing swap simulations and order book data
    

    """
    _instance = None

    def __new__(cls, *args, **kwargs):

        if cls._instance is None:
            cls._instance = super(DataManager, cls).__new__(cls)
        return cls._instance

    def __init__(self,
                 mexc_client_: MexcClient,
                 bitget_client_: BitgetClient,
                 kucoin_client_: KucoinClient,
                 jupiter_client_: JupiterClient,
                 odos_client_: OdosClient,
                 dexscreener_client_: DexscreenerClient,
                 moralis_client_: MoralisClient,
                 redis_client_: RedisClient):
        """
        Initialize the data manager with required clients.
        
        Args:
            mexc_client_ (MexcClient): MEXC exchange client
            bitget_client_ (BitgetClient): Bitget exchange client
            kucoin_client_ (KucoinClient): KuCoin exchange client
            jupiter_client_ (JupiterClient): Jupiter DEX client
            odos_client_ (OdosClient): Odos DEX client
            dexscreener_client_ (DexscreenerClient): Dexscreener API client
            moralis_client_ (MoralisClient): Moralis API client
            redis_client_ (RedisClient): Redis client
        """
        if not hasattr(self, '_initialized'):
            self._cex_clients_dict = {
                CentralizedExchangeEnum.KUCOIN: kucoin_client_,
                CentralizedExchangeEnum.BITGET: bitget_client_,
                CentralizedExchangeEnum.MEXC: mexc_client_
            }
            self._dex_clients_dict = {
                DecentralizedExchangeEnum.JUPITER: jupiter_client_,
                DecentralizedExchangeEnum.ODOS: odos_client_
            }
            self._dexscreener_client = dexscreener_client_
            self._moralis_client = moralis_client_
            self._redis_client = redis_client_
            self._last_update_prices = None
            self._last_update_coins = None
            self._update_prices_timeout = 10
            self._update_coins_timeout = 120
            self._recent_volume_length = 60
            self._cex_coin_dict: dict[CentralizedExchangeEnum, set[str]] = dict()
            self._chain_coin_dict: dict[ChainEnum, list[str]] = dict()
            self._initialized = True

    @classmethod
    def initialize(cls, config: ManagerConfig):
        """
        Initialize the singleton instance with configuration.
        
        Args:
            config (ManagerConfig): Configuration for the data manager
            
        Raises:
            RuntimeError: If the manager is already initialized
        """
        if cls._instance:
            raise RuntimeError("DataManager is already initialized. Use get_instance() to access it.")
        instance = cls.__new__(cls)
        instance.__init__(mexc_client_=config.mexc_client,
                          bitget_client_=config.bitget_client,
                          kucoin_client_=config.kucoin_client,
                          jupiter_client_=config.jupiter_client,
                          odos_client_=config.odos_client,
                          dexscreener_client_=config.dexscreener_client,
                          moralis_client_=config.moralis_client,
                          redis_client_=config.redis_client)
        instance._update_prices_timeout = config.update_prices_timeout
        instance._update_coins_timeout = config.update_coins_timeout
        instance._recent_volume_length = 60

    @classmethod
    def get_instance(cls) -> 'DataManager':
        """
        Get the singleton instance.
        
        Returns:
            DataManager: Singleton instance
            
        Raises:
            RuntimeError: If the manager is not initialized
        """
        if not cls._instance:
            raise RuntimeError("DataManager has not been initialized. Call initialize() first.")
        return cls._instance

    async def continuous_price_collection(self):
        """
        Continuously collect price data from all exchanges.
        
        This method:
        1. Creates initial arbitrage coin list
        2. Continuously updates prices
        3. Periodically updates coin list
        """
        await self._create_arbitrage_coin_list()
        self._last_update_coins = time()
        while True:
            await self._price_collection()
            self._last_update_prices = time()
            if time() - self._last_update_coins > self._update_coins_timeout:
                await self._create_arbitrage_coin_list()
                self._last_update_coins = time()
            await asyncio.sleep(self._update_prices_timeout - time() + self._last_update_prices)

    async def get_cex_recent_volume(self,
                                    body: CexDataInput) -> VolumeResponse:
        """
        Get recent volume data for a coin from a CEX.
        
        Args:
            body (CexDataInput): Input data containing exchange and coin information
            
        Returns:
            VolumeResponse: Volume data for the specified coin
        """
        client = self._cex_clients_dict[CentralizedExchangeEnum[body.cex]]
        return await client.get_recent_volume(symbol=body.coin, m1_interval=self._recent_volume_length)

    async def get_onchain_coin_statistics(self,
                                          body: OnchainDataInput) -> OnchainCoinDataResponse:
        """
        Get on-chain statistics for a coin.
        
        Args:
            body (OnchainDataInput): Input data containing chain and contract address
            
        Returns:
            OnchainCoinDataResponse: On-chain statistics for the specified coin
        """
        return await self._dexscreener_client.get_onchain_stats(body.ca, ChainEnum[body.chain])

    async def get_swap_simulation(self,
                                  body: SwapSimulationInput) -> SwapSimulationResponse:
        """
        Simulate a token swap.
        
        Args:
            body (SwapSimulationInput): Input data containing swap parameters
            
        Returns:
            SwapSimulationResponse: Simulation results for the swap
        """
        side = SideEnum[body.side]
        if side == SideEnum.BUY:
            src_ca = ChainEnum[body.chain].value.usdt_address
            dst_ca = body.ca
            src_decimals = await self._moralis_client.get_decimals(contract_address=ChainEnum[body.chain].value.usdt_address,
                                                                   chain=ChainEnum[body.chain])
            dst_decimals = await self._moralis_client.get_decimals(contract_address=body.ca,
                                                                   chain=ChainEnum[body.chain])
        else:
            dst_ca = ChainEnum[body.chain].value.usdt_address
            src_ca = body.ca
            src_decimals = await self._moralis_client.get_decimals(contract_address=body.ca,
                                                                   chain=ChainEnum[body.chain])
            dst_decimals = await self._moralis_client.get_decimals(contract_address=ChainEnum[body.chain].value.usdt_address,
                                                                   chain=ChainEnum[body.chain])
        client = self._dex_clients_dict[ChainEnum[body.chain].value.supported_dex]
        return await client.simulate_swap(chain=ChainEnum[body.chain],
                                          amount=body.amount,
                                          src_ca=src_ca,
                                          dst_ca=dst_ca,
                                          src_decimals=10**src_decimals,
                                          dst_decimals=10**dst_decimals)

    async def get_cex_orderbook(self,
                                body: CexDataInput) -> OrderBookResponse:
        """
        Get order book data for a coin from a CEX.
        
        Args:
            body (CexDataInput): Input data containing exchange and coin information
            
        Returns:
            OrderBookResponse: Order book data for the specified coin
        """
        client = self._cex_clients_dict[CentralizedExchangeEnum[body.cex]]
        return await client.get_order_book(symbol=body.coin)

    async def end_clients(self):
        """
        Close all client connections.
        """
        for client in self._dex_clients_dict.values():
            await client.end_client()
        for client in self._cex_clients_dict.values():
            await client.end_client()
        await self._dexscreener_client.end_client()
        await self._moralis_client.end_client()

    async def _create_arbitrage_coin_list(self):
        coins_dict: dict[str, ChainCoin] = dict()
        self._cex_coin_dict = dict()
        self._chain_coin_dict = dict()
        for exchange in self._cex_clients_dict.values():
            await exchange.query_all_currencies_info(coins_dict)
        for chain_coin in list(coins_dict.values()):
            if not self._chain_coin_dict.get(chain_coin.chain):
                self._chain_coin_dict[chain_coin.chain] = list()
            self._chain_coin_dict[chain_coin.chain].append(chain_coin.address)
            for cex_coin in chain_coin.centralized_exchange:
                if not self._cex_coin_dict.get(cex_coin.cex):
                    self._cex_coin_dict[cex_coin.cex] = set()
                self._cex_coin_dict[cex_coin.cex].add(cex_coin.name)
        await self._redis_client.set_coin_list(coin_list=list(coins_dict.values()),
                                               ttl=2*self._update_coins_timeout)

    async def _price_collection(self):
        exchange_dict: dict[str, dict] = dict()
        for name, exchange in self._cex_clients_dict.items():
            prices = await exchange.get_prices(self._cex_coin_dict[name])
            if prices:
                exchange_dict[name.name] = prices
        for chain, coins in self._chain_coin_dict.items():
            exchange = self._dex_clients_dict[chain.value.supported_dex]
            prices = await exchange.get_prices(chain, coins)
            if len(prices) > 0:
                exchange_dict[chain.name] = prices
        await self._redis_client.update_prices(exchange_dict=exchange_dict,
                                               ttl=2*self._update_prices_timeout)
