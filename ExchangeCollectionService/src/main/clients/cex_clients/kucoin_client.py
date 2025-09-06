import inspect

from typing import Optional

from ..common import BaseClient
from ...domain.response_dto import VolumeResponse, OrderBookResponse
from ...enums import ChainEnum
from ...exceptions.exceptions import ServiceUnavailableError, DataValidationError, BadRequestError
from ...utils.helper import dict_type_check
from ...domain.coin import CexCoin, ChainCoin
from ...enums import CentralizedExchangeEnum


class KucoinClient(BaseClient):
    """
    Client for interacting with the KuCoin cryptocurrency exchange API.
    
    This class provides functionality for:
    - Querying currency information
    - Getting real-time prices
    - Retrieving trading volume data
    - Accessing order book data
    - Managing exchange-specific operations

    """
    BASE_URL: str = "https://api.kucoin.com"

    def __init__(self,
                 base_fee: float,
                 max_retry: int,
                 request_timeout: int = 1):
        """
        Initialize the KuCoin client.
        
        Args:
            base_fee (float): Base fee for trading operations
            max_retry (int): Maximum number of retry attempts
            request_timeout (int): Request timeout in seconds
        """
        super().__init__(base_url=self.BASE_URL,
                         max_retry=max_retry,
                         request_timeout=request_timeout)
        self._base_fee = base_fee

    def get_client_name(self) -> str:
        """
        Get the name of the client.
        
        Returns:
            str: Name of the client (KUCOIN)
        """
        return "KUCOIN"

    async def query_all_currencies_info(self, result_dict: dict[str, ChainCoin]):
        """
        Query information about all available currencies on KuCoin.
        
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
        endpoint = "/api/v3/currencies"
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
            'currency': str,
            'chains': list
        }
        network_structure = {
            'contractAddress': str,
            'isDepositEnabled': bool,
            'confirms': int,
            'chainName': str,
            'isWithdrawEnabled': bool,
            'withdrawalMinFee': str
        }
        supported_chains_dict = dict()
        for chain in ChainEnum:
            supported_chains_dict[chain.value.exchange_names[CentralizedExchangeEnum.KUCOIN]] = chain
        supported_chain_names = [chain.value.exchange_names[CentralizedExchangeEnum.KUCOIN] for chain in ChainEnum]
        for coin in data:
            if dict_type_check(coin, coin_structure):
                for network in coin['chains']:
                    if dict_type_check(network, network_structure):
                        if network['chainName'] in supported_chain_names \
                                and network['contractAddress'] != '' \
                                and network['isDepositEnabled'] \
                                and network['isWithdrawEnabled'] \
                                and commission_data.get(coin['currency']):
                            cex_coin = CexCoin(name=coin['currency'],
                                               cex=CentralizedExchangeEnum.KUCOIN,
                                               min_confirmation=network['confirms'],
                                               withdraw_fee=float(network['withdrawalMinFee']),
                                               taker_fee=commission_data[coin['currency']])
                            if not result_dict.get(network['contractAddress']):
                                chain_coin = ChainCoin(
                                    address=network['contractAddress'],
                                    chain=supported_chains_dict[network['chainName']],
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
        endpoint = "/api/v1/market/allTickers"
        data = await self._inner_request(endpoint=endpoint,
                                         method='GET')
        data_structure = {
            'data': dict
        }
        if not dict_type_check(data, data_structure):
            return None
        else:
            data = data['data']
        ticker_structure = {
            'ticker': list
        }
        if not dict_type_check(data, ticker_structure):
            return None
        else:
            data = data['ticker']
        symbol_structure = {
            'symbol': str,
            'last': str
        }
        result_dict: dict[str, float] = dict()
        for symbol in data:
            if dict_type_check(symbol, symbol_structure):
                name = symbol['symbol']
                if name[-4:] == 'USDT' and name[:-5] in symbols:
                    result_dict[name[:-5]] = float(symbol['last'])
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
        timestamp = await self._get_server_time()
        if not timestamp:
            raise ServiceUnavailableError()
        timestamp = int(timestamp / 1000)
        start_time = timestamp - (60 * (m1_interval + 1))
        endpoint = "/api/v1/market/candles"
        params = dict()
        params['symbol'] = symbol + '-USDT'
        params['type'] = '1min'
        params['startAt'] = start_time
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
            if isinstance(kline, list) and len(kline) == 7 and isinstance(kline[6], str):
                volume += float(kline[6])
        return VolumeResponse(volume=int(volume))

    async def get_order_book(self, symbol: str) -> OrderBookResponse:
        """
        Get the order book for a symbol.
        
        Args:
            symbol (str): Trading symbol
            
        Returns:
            OrderBookResponse: Order book data containing asks and bids
            
        Raises:
            ServiceUnavailableError: If the service is unavailable
            DataValidationError: If the response data is invalid
        """
        endpoint = "/api/v1/market/orderbook/level2_100"
        params = dict()
        params['symbol'] = symbol + '-USDT'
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
        endpoint = "/api/v2/symbols"
        data = await self._inner_request(endpoint=endpoint,
                                         method="GET")
        if not data:
            return None
        data_structure = {
            'data': list
        }
        symbol_structure = {
            'quoteCurrency': str,
            'baseCurrency': str,
            'takerFeeCoefficient': str,
            'enableTrading': bool,
            'feeCategory': int
        }
        result_dict: dict[str, float] = dict()
        if dict_type_check(data, data_structure):
            for symbol in data['data']:
                if dict_type_check(symbol, symbol_structure):
                    if symbol['quoteCurrency'] == 'USDT' and symbol['enableTrading']:
                        fee_category = symbol['feeCategory']
                        fee_coefficient = float(symbol['takerFeeCoefficient'])
                        result_dict[symbol['baseCurrency']] = self._base_fee * fee_category * fee_coefficient
        return result_dict

    async def _get_server_time(self) -> Optional[int]:
        endpoint = "/api/v1/timestamp"
        data = await self._inner_request(endpoint=endpoint,
                                         method='GET')
        data_structure = {
            'data': int
        }
        if dict_type_check(data, data_structure):
            return data['data']
        return None

    async def _outer_request(self, **kwargs) -> Optional[dict]:
        data = await super()._outer_request(**kwargs)
        bad_response_structure = {
            'msg': str
        }
        if dict_type_check(data, bad_response_structure):
            raise BadRequestError(f"{self.get_client_name()}: Bad request error: {data['msg']}")
        return data
