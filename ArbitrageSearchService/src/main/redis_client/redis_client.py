from redis.asyncio import Redis
import orjson

from ..domain.arbitrage_opportunity import ArbitrageOpportunities
from ..domain.coin import ChainCoin
from ..enums import ActionEnum, CentralizedExchangeEnum, ChainEnum


class RedisClient:
    """
    Asynchronous Redis client for managing data streams, prices, and coin information in the arbitrage search system.
    
    This client handles:
    - Event-based communication through Redis streams
    - Price data storage and retrieval for different chains and exchanges
    - Coin information management
    - Arbitrage opportunities publishing
    """
    
    def __init__(self,
                 client: Redis,
                 input_stream_name: str = "notifier",
                 output_stream_name: str = "opportunities",
                 block_time: int = 1000):
        """
        Initialize the Redis client.
        
        Args:
            client (Redis): Redis connection instance
            input_stream_name (str, optional): Name of the input stream. Defaults to "notifier".
            output_stream_name (str, optional): Name of the output stream. Defaults to "opportunities".
            block_time (int, optional): Blocking time in milliseconds. Defaults to 1000.
        """
        self._client = client
        self._input_stream_name = input_stream_name
        self._output_stream_name = output_stream_name
        self._block_time = block_time

    async def wait_for_event(self) -> ActionEnum:
        """
        Wait for and process events from the Redis input stream.
        
        This method blocks until a message is received in the input stream.
        The message is expected to contain an action type that determines
        the next operation to perform.
        
        Returns:
            ActionEnum: The type of event received from the stream
            
        Note:
            The method will block for _block_time milliseconds between checks
            for new messages.
        """
        while True:
            messages = await self._client.xread(
                streams={self._input_stream_name: "$"},
                count=1,
                block=self._block_time
            )
            if messages:
                break
        message_dict = messages[0][1][0][1]
        message_dict = {key.decode(): value.decode().strip('"') for key, value in message_dict.items()}
        return ActionEnum[message_dict['msg']]

    async def get_prices(self) -> dict:
        """
        Retrieve current prices for all supported chains and centralized exchanges.
        
        This method fetches price data for:
        - All supported blockchain networks (from ChainEnum)
        - All supported centralized exchanges (from CentralizedExchangeEnum)
        
        Returns:
            dict: A dictionary containing price data where:
                - Keys are ChainEnum and CentralizedExchangeEnum values
                - Values are dictionaries containing price information
                
        Note:
            If no data is found for a particular chain or exchange,
            an empty dictionary is returned for that key.
        """
        prices_dict = dict()
        for chain in ChainEnum:
            bytes_data = await self._client.get(chain.name)
            if bytes_data:
                prices_dict[chain] = orjson.loads(bytes_data)
            else:
                prices_dict[chain] = dict()
        for cex in CentralizedExchangeEnum:
            bytes_data = await self._client.get(cex.name)
            if bytes_data:
                prices_dict[cex] = orjson.loads(bytes_data)
            else:
                prices_dict[cex] = dict()
        return prices_dict

    async def get_coins(self) -> list[ChainCoin]:
        """
        Retrieve the list of supported coins from Redis.
        
        This method fetches coin information stored under the "COINS" key
        and converts the data into ChainCoin objects.
        
        Returns:
            list[ChainCoin]: A list of ChainCoin objects.
                
        Note:
            Returns an empty list if no coin data is found.
        """
        bytes_data = await self._client.get("COINS")
        if bytes_data:
            res_list = list()
            coins = orjson.loads(bytes_data)
            for coin in coins:
                coin['chain'] = ChainEnum[coin['chain']]
                res_list.append(ChainCoin(**coin))
            return res_list
        return []

    async def push_opportunities(self, arbitrages: list[ArbitrageOpportunities]):
        """
        Publish found arbitrage opportunities to the Redis output stream.
        
        This method serializes the arbitrage opportunities and publishes them
        to the configured output stream for further processing.
        
        Args:
            arbitrages (list[ArbitrageOpportunities]): List of arbitrage opportunities to publish
            
        Note:
            The opportunities are serialized to JSON format before being published.
        """
        bytes_data = orjson.dumps([arbitrage.model_dump(mode="json") for arbitrage in arbitrages])
        await self._client.xadd(self._output_stream_name, {'data': bytes_data})
