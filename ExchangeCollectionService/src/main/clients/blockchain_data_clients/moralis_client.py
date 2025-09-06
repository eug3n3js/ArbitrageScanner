import inspect
from typing import Optional

from ..common import BaseClient
from ...enums import ChainEnum
from ...exceptions.exceptions import DataValidationError, ServiceUnavailableError, ResponseError, \
    ConfigurationError, RateLimitExceededError
from ...utils.helper import dict_type_check


class MoralisWrapperClient(BaseClient):
    """
    Wrapper client for Moralis API endpoints.
    
    This class provides a base implementation for making requests to Moralis API endpoints
    with proper error handling and rate limiting.

    """
    def __init__(self,
                 base_url: str,
                 max_retry: int,
                 request_timeout: int = 1):
        """
        Initialize the Moralis wrapper client.
        
        Args:
            base_url (str): Base URL for the Moralis API
            max_retry (int): Maximum number of retry attempts
            request_timeout (int): Request timeout in seconds
        """
        super().__init__(base_url=base_url,
                         max_retry=max_retry,
                         request_timeout=request_timeout)

    def get_client_name(self) -> str:
        """
        Get the name of the client.
        
        Returns:
            str: Name of the client (MORALIS)
        """
        return "MORALIS"

    async def request(self, **kwargs):
        """
        Make a request to the Moralis API.
        
        Args:
            **kwargs: Arguments for the request
            
        Returns:
            dict: Response data from the API
        """
        return await self._request(**kwargs)


class MoralisClient:
    """
    Client for interacting with the Moralis blockchain data API.
    
    This class provides functionality for:
    - Getting token decimals for different blockchains
    - Handling both ERC-20 and Solana token metadata
    - Managing API requests with proper authentication
    
    Attributes:
        BASE_ERC_URL (str): Base URL for ERC-20 token endpoints
        BASE_SOL_URL (str): Base URL for Solana token endpoints
        _headers (dict): Headers required for API authentication
        erc_client (MoralisWrapperClient): Client for ERC-20 endpoints
        sol_client (MoralisWrapperClient): Client for Solana endpoints
    """
    BASE_ERC_URL: str = "https://deep-index.moralis.io"
    BASE_SOL_URL: str = "https://solana-gateway.moralis.io"

    def __init__(self,
                 api_key: str,
                 max_retry: int,
                 request_timeout: int = 1):
        """
        Initialize the Moralis client.
        
        Args:
            api_key (str): Moralis API key
            max_retry (int): Maximum number of retry attempts
            request_timeout (int): Request timeout in seconds
        """
        self._headers = {
            'accept': 'application/json',
            'X-API-Key': api_key
        }
        self.erc_client = MoralisWrapperClient(self.BASE_ERC_URL, max_retry, request_timeout)
        self.sol_client = MoralisWrapperClient(self.BASE_SOL_URL, max_retry, request_timeout)

    async def get_decimals(self, contract_address: str, chain: ChainEnum) -> int:
        """
        Get the number of decimals for a token.
        
        Args:
            contract_address (str): Token contract address
            chain (ChainEnum): Blockchain network
            
        Returns:
            int: Number of decimals for the token
            
        Raises:
            ServiceUnavailableError: If the service is unavailable
            DataValidationError: If the response data is invalid
        """
        if chain.name == ChainEnum.SOLANA.name:
            return await self._get_sol_decimals(contract_address)
        else:
            return await self._get_erc_decimals(contract_address, chain)

    async def _get_sol_decimals(self, contract_address: str) -> int:
        endpoint = f"/token/mainnet/{contract_address}/metadata"
        data = await self._outer_request(self.sol_client,
                                         endpoint=endpoint,
                                         headers=self._headers,
                                         method="GET")
        if not data:
            raise ServiceUnavailableError()
        data_structure = {
            'decimals': str
        }
        if not dict_type_check(data, data_structure):
            self.sol_client.logger.error(f"DataValidationError {inspect.currentframe().f_code.co_name}() \n"
                                         "Got: " + str(data) + "\n")
            raise DataValidationError()
        return int(data['decimals'])

    async def _get_erc_decimals(self, contract_address: str, chain: ChainEnum) -> Optional[int]:
        chain_dict = {
            ChainEnum.ETHEREUM.name: 'eth',
            ChainEnum.BSC.name: 'bsc',
            ChainEnum.BASE.name: 'base',
        }
        chain_name: str = chain_dict.get(chain.name)
        endpoint = f"/api/v2.2/erc20/metadata"
        params = dict()
        params['chain'] = chain_name
        params['addresses'] = [contract_address]
        data = await self._outer_request(self.erc_client,
                                         endpoint=endpoint,
                                         params=params,
                                         headers=self._headers,
                                         method="GET")
        if not data:
            raise ServiceUnavailableError()
        if not isinstance(data, list) or len(data) != 1:
            self.erc_client.logger.error(f"DataValidationError {inspect.currentframe().f_code.co_name}() \n"
                                         "Got: " + str(data) + "\n")
            raise DataValidationError()
        else:
            data = data[0]
        data_structure = {
            'decimals': str
        }
        if not dict_type_check(data, data_structure):
            self.erc_client.logger.error(f"DataValidationError {inspect.currentframe().f_code.co_name}() \n"
                                         "Got: " + str(data) + "\n")
            raise DataValidationError()
        return int(data['decimals'])

    async def end_client(self):
        """
        Close all client connections.
        """
        await self.erc_client.end_client()
        await self.sol_client.end_client()

    @staticmethod
    async def _outer_request(client: MoralisWrapperClient, **kwargs):
        try:
            data = await client.request(**kwargs)
        except (ResponseError, RateLimitExceededError, ConfigurationError) as e:
            client.logger.error(f"{client.get_client_name()}: \n"
                                f"KWARGS: {kwargs} \n"
                                f"Error: {str(e)} \n")
        else:
            return data
        return None
