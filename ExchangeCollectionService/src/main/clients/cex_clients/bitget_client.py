import inspect
from typing import Optional

from ..common import BaseClient
from ...domain.response_dto import VolumeResponse, OrderBookResponse
from ...domain.coin import CexCoin, ChainCoin
from ...enums import CentralizedExchangeEnum, ChainEnum
from ...exceptions.exceptions import DataValidationError, ServiceUnavailableError
from ...utils.helper import dict_type_check, convert_to_bool


class BitgetClient(BaseClient):
    """
    Client for interacting with the Bitget cryptocurrency exchange API.
    
    This class provides functionality for:
    - Querying currency information
    - Getting real-time prices
    - Retrieving trading volume data
    - Accessing order book data
    - Managing exchange-specific operations
    
    """
    BASE_URL: str = "https://api.bitget.com"

    def __init__(self,
                 max_retry: int,
                 request_timeout: int = 1):
        """
        Initialize the Bitget client.
        
        Args:
            max_retry (int): Maximum number of retry attempts
            request_timeout (int): Request timeout in seconds
        """
        super().__init__(base_url=self.BASE_URL,
                         max_retry=max_retry,
                         request_timeout=request_timeout)

    def get_client_name(self) -> str:
        """
        Get the name of the client.
        
        Returns:
            str: Name of the client (BITGET)
        """
        return "BITGET"

    async def query_all_currencies_info(self, result_dict: dict[str, ChainCoin]):
        """
        Query information about all available currencies on Bitget.
        
        This method:
        1. Retrieves commission data
        2. Fetches currency information
        3. Processes and validates the data
        4. Updates the result dictionary with currency information
        
        Args:
            result_dict (dict[str, ChainCoin]): Dictionary to store currency information
        """
        commission_data = await self._query_exchange_info()
        if not commission_data:
            return
        endpoint = "/api/v2/spot/public/coins"
        data = await self._inner_request(endpoint=endpoint,
                                         method="GET")
        data_structure = {
            "data": list
        }
        if not dict_type_check(data, data_structure):
            return
        else:
            data = data['data']
        coin_structure = {
            "coin": str,
            'chains': list
        }
        network_structure = {
            'contractAddress': str,
            'rechargeable': str,
            'depositConfirm': str,
            'chain': str,
            'withdrawable': str,
            'withdrawFee': str,
            'congestion': str
        }
        supported_chains_dict = dict()
        for chain in ChainEnum:
            supported_chains_dict[chain.value.exchange_names[CentralizedExchangeEnum.BITGET]] = chain
        supported_chain_names = [chain.value.exchange_names[CentralizedExchangeEnum.BITGET] for chain in ChainEnum]
        for coin in data:
            if dict_type_check(coin, coin_structure):
                for network in coin['chains']:
                    if dict_type_check(network, network_structure):
                        if network['chain'] in supported_chain_names \
                                and network['contractAddress'] != '' \
                                and convert_to_bool(network['rechargeable']) is True \
                                and convert_to_bool(network['withdrawable']) is True \
                                and network['congestion'] == 'normal' \
                                and commission_data.get(coin['coin']):
                            cex_coin = CexCoin(name=coin['coin'],
                                               cex=CentralizedExchangeEnum.BITGET,
                                               min_confirmation=int(network['depositConfirm']),
                                               withdraw_fee=float(network['withdrawFee']),
                                               taker_fee=commission_data[coin['coin']])
                            if not result_dict.get(network['contractAddress']):
                                chain_coin = ChainCoin(
                                    address=network['contractAddress'],
                                    chain=supported_chains_dict[network['chain']],
                                    centralized_exchange=[cex_coin]
                                )
                                result_dict[network['contractAddress']] = chain_coin
                            else:
                                result_dict[network['contractAddress']].centralized_exchange.append(cex_coin)

    async def get_prices(self, symbols: set[str]) -> Optional[dict]:
        """
        Get current prices for specified symbols.
        
        Args:
            symbols (set[str]): Set of symbol names to get prices for
            
        Returns:
            Optional[dict]: Dictionary mapping symbols to their prices, or None if request fails
        """
        endpoint = "/api/v2/spot/market/tickers"
        data = await self._inner_request(endpoint=endpoint,
                                         method='GET')
        data_structure = {
            'data': list
        }
        if not dict_type_check(data, data_structure):
            return None
        else:
            data = data['data']
        symbol_structure = {
            'symbol': str,
            'lastPr': str
        }
        result_dict: dict[str, float] = dict()
        for symbol in data:
            if dict_type_check(symbol, symbol_structure):
                name = symbol['symbol']
                if name[-4:] == 'USDT' and name[:-4] in symbols:
                    result_dict[name[:-4]] = float(symbol['lastPr'])
        return result_dict

    async def get_recent_volume(self, symbol: str, m1_interval: int) -> VolumeResponse:
        """
        Get recent trading volume for a symbol.
        
        Args:
            symbol (str): Trading symbol
            m1_interval (int): Number of 1-minute intervals to consider
            
        Returns:
            VolumeResponse: Volume data for the specified symbol
            
        Raises:
            ServiceUnavailableError: If the service is unavailable
            DataValidationError: If the response data is invalid
        """
        endpoint = "/api/v2/spot/market/candles"
        params = dict()
        params['symbol'] = symbol + 'USDT'
        params['granularity'] = '1min'
        params['limit'] = m1_interval
        data = await self._outer_request(endpoint=endpoint,
                                         method="GET",
                                         params=params)
        if not data:
            raise ServiceUnavailableError()
        data_structure = {
            'data': list
        }
        if not dict_type_check(data, data_structure):
            self.logger.error(f"DataValidationError {inspect.currentframe().f_code.co_name}() \n"
                              "Got: " + str(data) + "\n")
            raise DataValidationError()
        else:
            data = data['data']
        volume = 0
        for kline in data:
            if isinstance(kline, list) and len(kline) == 8 and isinstance(kline[7], str):
                volume += float(kline[7])
        return VolumeResponse(volume=int(volume))

    async def get_order_book(self, symbol: str, limit: int = 150) -> OrderBookResponse:
        """
        Get the order book for a symbol.
        
        Args:
            symbol (str): Trading symbol
            limit (int): Maximum number of orders to retrieve (default: 150)
            
        Returns:
            OrderBookResponse: Order book data containing asks and bids
            
        Raises:
            ServiceUnavailableError: If the service is unavailable
            DataValidationError: If the response data is invalid
        """
        endpoint = "/api/v2/spot/market/orderbook"
        params = dict()
        params['symbol'] = symbol + 'USDT'
        params['limit'] = limit
        data = await self._outer_request(endpoint=endpoint,
                                         method="GET",
                                         params=params)
        if not data:
            raise ServiceUnavailableError()
        data_structure = {
            'data': dict
        }
        if not dict_type_check(data, data_structure):
            self.logger.error(f"DataValidationError {inspect.currentframe().f_code.co_name}() \n"
                              "Got: " + str(data) + "\n")
            raise DataValidationError()
        else:
            data = data['data']
        data_structure = {
            'asks': list,
            'bids': list
        }
        if not dict_type_check(data, data_structure):
            self.logger.error(f"DataValidationError {inspect.currentframe().f_code.co_name}() \n"
                              "Got: " + str(data) + "\n")
            raise DataValidationError()
        asks: list[list[float, float]] = list()
        bids: list[list[float, float]] = list()
        for ask in data['asks']:
            if isinstance(ask, list) and len(ask) == 2 and isinstance(ask[0], str) and isinstance(ask[1], str):
                asks.append([float(ask[0]), float(ask[1])])
        for bid in data['bids']:
            if isinstance(bid, list) and len(bid) == 2 and isinstance(bid[0], str) and isinstance(bid[1], str):
                bids.append([float(bid[0]), float(bid[1])])

        return OrderBookResponse(asks=asks,
                                 bids=bids)

    async def _query_exchange_info(self) -> Optional[dict]:
        endpoint = "/api/v2/spot/public/symbols"
        data = await self._inner_request(endpoint=endpoint,
                                         method="GET")
        if not data:
            return None
        data_structure = {
            'data': list
        }
        symbol_structure = {
            'quoteCoin': str,
            'baseCoin': str,
            'takerFeeRate': str,
            'status': str
        }
        result_dict: dict[str, float] = dict()
        if dict_type_check(data, data_structure):
            for symbol in data['data']:
                if dict_type_check(symbol, symbol_structure):
                    if symbol['quoteCoin'] == 'USDT' and symbol['status'] == 'online':
                        result_dict[symbol['baseCoin']] = float(symbol['takerFeeRate'])
        return result_dict
