from ..clients.collection_client import CollectionClient
from ..clients.redis import RedisClient
from ..dto import CexSwapSimulationInput, CexSwapSimulationResponse, DexSwapSimulationInput, DexSwapSimulationResponse
from ..enums import SideEnum


class SimulationService:
    """Simulation service implementing singleton pattern.
    
    Handles DEX and CEX swap simulations.
    
    """
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(SimulationService, cls).__new__(cls)
        return cls._instance

    def __init__(self,
                 collection_client: CollectionClient,
                 redis_client: RedisClient):
        """Initializes SimulationService instance.
        
        Args:
            collection_client (CollectionClient): Collection service client
            redis_client (RedisClient): Redis client instance
        """
        if not hasattr(self, '_initialized'):
            self.collection_client = collection_client
            self.redis_client = redis_client
            self.order_book_ttl = 30
            self._initialized = True

    @classmethod
    def initialize(cls,
                   collection_client: CollectionClient,
                   redis_client: RedisClient,
                   order_book_ttl: int = 30):
        """Initializes SimulationService singleton instance.
        
        Args:
            collection_client (CollectionClient): Collection service client
            redis_client (RedisClient): Redis client instance
            order_book_ttl (int, optional): Order book cache TTL. Defaults to 30.
            
        Raises:
            RuntimeError: If service is already initialized
        """
        if cls._instance:
            raise RuntimeError("SimulationService is already initialized. Use get_instance() to access it.")
        instance = cls.__new__(cls)
        instance.__init__(collection_client=collection_client,
                          redis_client=redis_client)
        instance.order_book_ttl = order_book_ttl

    @classmethod
    def get_instance(cls) -> 'SimulationService':
        """Gets singleton instance.
        
        Returns:
            SimulationService: Singleton instance
            
        Raises:
            RuntimeError: If service is not initialized
        """
        if not cls._instance:
            raise RuntimeError("SimulationService has not been initialized. Call initialize() first.")
        return cls._instance

    async def simulate_dex_swap(self, swap_data: DexSwapSimulationInput) -> DexSwapSimulationResponse:
        """Simulates DEX swap.
        
        Args:
            swap_data (DexSwapSimulationInput): Swap parameters
            
        Returns:
            DexSwapSimulationResponse: Simulation results
        """
        return await self.collection_client.get_swap_simulation(swap_data)

    async def simulate_cex_swap(self, swap_data: CexSwapSimulationInput) -> CexSwapSimulationResponse:
        """Simulates CEX swap.
        
        Args:
            swap_data (CexSwapSimulationInput): Swap parameters
            
        Returns:
            CexSwapSimulationResponse: Simulation results
        """
        order_book = await self.redis_client.get_orderbook(cex=swap_data.cex,
                                                           coin=swap_data.coin)
        if not order_book:
            order_book = await self.collection_client.get_cex_order_book(cex=swap_data.cex,
                                                                         coin=swap_data.coin)
            await self.redis_client.save_orderbook(orderbook=order_book,
                                                   cex=swap_data.cex,
                                                   coin=swap_data.coin,
                                                   ttl=self.order_book_ttl)
        side = SideEnum[swap_data.side]
        total_executed = 0
        amount_to_execute = swap_data.amount
        if side == SideEnum.BUY:
            for level in order_book.asks:
                price = level[0]
                quantity = level[1]
                if amount_to_execute > price * quantity:
                    amount_to_execute -= price * quantity
                    total_executed += quantity
                else:
                    total_executed += (amount_to_execute / price)
                    break
        else:
            for level in order_book.bids:
                price = level[0]
                quantity = level[1]
                if amount_to_execute > quantity:
                    amount_to_execute -= quantity
                    total_executed += quantity * price
                else:
                    total_executed += (amount_to_execute * price)
                    break
        return CexSwapSimulationResponse(out_amount=total_executed)
