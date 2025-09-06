import inspect
from typing import Optional
from urllib.parse import urlencode

from ..common import BaseClient
from ...domain.response_dto import OrderBookResponse, VolumeResponse
from ...domain.coin import CexCoin, ChainCoin
from ...enums import ChainEnum, CentralizedExchangeEnum
from ...exceptions.exceptions import ServiceUnavailableError, DataValidationError
from ...utils.helper import dict_type_check
from ...utils.signature_generator import SignatureGenerator


class MexcClient(BaseClient):
    """
    Client for interacting with the MEXC cryptocurrency exchange API.
    
    This class provides functionality for:
    - Querying currency information
    - Getting real-time prices
    - Retrieving trading volume data
    - Accessing order book data
    - Managing exchange-specific operations with authentication

    """
    BASE_URL: str = "https://api.mexc.com"

    def __init__(self, api_key: str,
                 api_secret: str,
                 max_retry: int,
                 request_timeout: int = 1):
        """
        Initialize the MEXC client.
        
        Args:
            api_key (str): API key for authentication
            api_secret (str): API secret for signature generation
            max_retry (int): Maximum number of retry attempts
            request_timeout (int): Request timeout in seconds
        """
        super().__init__(base_url=self.BASE_URL,
                         max_retry=max_retry,
                         request_timeout=request_timeout)
        self._api_key = api_key
        self._signature_generator = SignatureGenerator(api_secret)
        self._default_header = {
            "Content-Type": "application/json",
            "X-MEXC-APIKEY": self._api_key
        }

    def get_client_name(self) -> str:
        """
        Get the name of the client.
        
        Returns:
            str: Name of the client (MEXC)
        """
        return "MEXC"

    async def query_all_currencies_info(self, result_dict: dict[str, ChainCoin]):
        """
        Query information about all available currencies on MEXC.
        
        This method:
        1. Retrieves commission data
        2. Fetches currency information with authentication
        3. Processes and validates the data
        4. Updates the result dictionary with currency information
        
        Args:
            result_dict (dict[str, ChainCoin]): Dictionary to store currency information
        """
        commission_data = await self._query_exchange_info()
        if not commission_data:
            return
        endpoint = "/api/v3/capital/config/getall"
        server_time = await self._get_server_time()
        if not server_time:
            return
        params = dict()
        params["timestamp"] = server_time
        params["recvWindow"] = 10000
        param_url = urlencode(params)
        params["signature"] = self._signature_generator.sign_message(param_url)
        data = await self._inner_request(endpoint=endpoint,
                                         method="GET",
                                         headers=self._default_header,
                                         params=params)
        coin_structure: dict[str, type] = {
            "coin": str,
            'networkList': list
        }
        network_structure: dict[str, type] = {
            'contract': str,
            'depositEnable': bool,
            'minConfirm': int,
            'netWork': str,
            'withdrawEnable': bool,
            'withdrawFee': str
        }
        supported_chains_dict = dict()
        for chain in ChainEnum:
            supported_chains_dict[chain.value.exchange_names[CentralizedExchangeEnum.MEXC]] = chain
        supported_chain_names = [chain.value.exchange_names[CentralizedExchangeEnum.MEXC] for chain in ChainEnum]
        if not isinstance(data, list):
            return
        for coin in data:
            if dict_type_check(coin, coin_structure):
                for network in coin['networkList']:
                    if dict_type_check(network, network_structure):
                        if network['netWork'] in supported_chain_names and network['contract'] != '' \
                                and network['depositEnable'] and network['withdrawEnable'] \
                                and commission_data.get(coin['coin']):
                            cex_coin = CexCoin(name=coin['coin'],
                                               cex=CentralizedExchangeEnum.MEXC,
                                               min_confirmation=network['minConfirm'],
                                               withdraw_fee=network['withdrawFee'],
                                               taker_fee=commission_data[coin['coin']])
                            if not result_dict.get(network['contract']):
                                chain_coin = ChainCoin(
                                    address=network['contract'],
                                    chain=supported_chains_dict[network['netWork']],
                                    centralized_exchange=[cex_coin]
                                )
                                result_dict[network['contract']] = chain_coin
                            else:
                                if cex_coin not in result_dict[network['contract']].centralized_exchange:
                                    result_dict[network['contract']].centralized_exchange.append(cex_coin)

    async def get_prices(self, symbols: set[str]) -> Optional[dict]:
        """
        Get current prices for specified symbols.
        
        Args:
            symbols (set[str]): Set of symbol names to get prices for
            
        Returns:
            Optional[dict]: Dictionary mapping symbols to their prices, or None if request fails
        """
        endpoint = "/api/v3/ticker/price"
        data = await self._inner_request(endpoint=endpoint,
                                         method='GET',
                                         headers=self._default_header)
        symbol_structure: dict[str, type] = {
            'symbol': str,
            'price': str
        }
        if not data:
            return None
        result_dict: dict[str, float] = dict()
        if not isinstance(data, list):
            return None
        for symbol in data:
            if dict_type_check(symbol, symbol_structure):
                name = symbol['symbol']
                if name[-4:] == 'USDT' and name[:-4] in symbols:
                    result_dict[name[:-4]] = float(symbol['price'])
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
        server_time = await self._get_server_time()
        if not server_time:
            raise ServiceUnavailableError()
        endpoint = "/api/v3/klines"
        params = dict()
        params['symbol'] = symbol + 'USDT'
        params['interval'] = '1m'
        params['limit'] = m1_interval
        params["timestamp"] = server_time
        params["recvWindow"] = 10000
        param_url = urlencode(params)
        params["signature"] = self._signature_generator.sign_message(param_url)
        data = await self._outer_request(endpoint=endpoint,
                                         method="GET",
                                         headers=self._default_header,
                                         params=params)
        if not data:
            raise ServiceUnavailableError()

        if not isinstance(data, list):
            self.logger.error(f"DataValidationError {inspect.currentframe().f_code.co_name}() \n"
                              "Got: " + str(data) + "\n")
            raise DataValidationError()
        volume = 0
        for kline in data:
            if isinstance(kline, list) and len(kline) == 8 and isinstance(kline[7], str):
                volume += float(kline[7])
        return VolumeResponse(volume=int(volume))

    async def get_order_book(self, symbol: str, limit: int = 5000) -> OrderBookResponse:
        """
        Get the order book for a symbol.
        
        Args:
            symbol (str): Trading symbol
            limit (int): Maximum number of orders to retrieve (default: 5000)
            
        Returns:
            OrderBookResponse: Order book data containing asks and bids
            
        Raises:
            ServiceUnavailableError: If the service is unavailable
            DataValidationError: If the response data is invalid
        """
        endpoint = "/api/v3/depth"
        params = dict()
        params['symbol'] = symbol + 'USDT'
        params['limit'] = limit
        data = await self._outer_request(endpoint=endpoint,
                                         method="GET",
                                         headers=self._default_header,
                                         params=params)
        if not data:
            raise ServiceUnavailableError()
        data_structure = {
            'asks': list,
            'bids': list
        }
        if not isinstance(data, dict):
            self.logger.error(f"DataValidationError {inspect.currentframe().f_code.co_name}() \n"
                              "Got: " + str(data) + "\n")
            raise DataValidationError()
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

    async def _query_exchange_info(self) -> Optional[dict[str, float]]:
        """
        Query exchange information including trading fees.
        
        Returns:
            Optional[dict[str, float]]: Dictionary mapping symbols to their trading fees, or None if request fails
        """
        endpoint = "/api/v3/exchangeInfo"
        data = await self._inner_request(endpoint=endpoint,
                                         method="GET",
                                         headers=self._default_header)
        if not data:
            return None
        data_structure: dict[str, type] = {
            'symbols': list
        }
        symbol_structure: dict[str, type] = {
            'quoteAsset': str,
            'baseAsset': str,
            'orderTypes': list,
            'takerCommission': str,
            'status': str
        }
        result_dict: dict[str, float] = dict()
        if dict_type_check(data, data_structure):
            for symbol in data['symbols']:
                if dict_type_check(symbol, symbol_structure):
                    if symbol['quoteAsset'] == "USDT" and symbol['status'] == "1" and 'MARKET' in symbol['orderTypes']:
                        result_dict[symbol['baseAsset']] = float(symbol['takerCommission'])
        return result_dict

    async def _get_server_time(self) -> Optional[int]:
        endpoint = "/api/v3/time"
        data = await self._inner_request(endpoint=endpoint,
                                         method="GET")
        time_structure = {
            'serverTime': int
        }
        if dict_type_check(data, time_structure):
            return data["serverTime"]
        return None
