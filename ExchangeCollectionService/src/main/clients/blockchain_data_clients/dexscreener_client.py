from ..common import BaseClient
from ...domain.response_dto import OnchainCoinDataResponse
from ...enums import ChainEnum
from ...exceptions.exceptions import ServiceUnavailableError
from ...utils.helper import dict_type_check


class DexscreenerClient(BaseClient):
    """
    Client for interacting with the Dexscreener blockchain data API.
    
    This class provides functionality for:
    - Getting on-chain statistics for tokens
    - Retrieving liquidity data
    - Accessing market cap information
    - Tracking trading volume and transaction counts

    """
    _BASE_URL: str = "https://api.dexscreener.com"
    _CHAIN_DICT = {
        ChainEnum.SOLANA: 'solana',
        ChainEnum.BASE: 'base',
        ChainEnum.BSC: 'bsc',
        ChainEnum.ETHEREUM: 'ethereum'
    }

    def __init__(self,
                 max_retry: int,
                 request_timeout: int = 1):
        """
        Initialize the Dexscreener client.
        
        Args:
            max_retry (int): Maximum number of retry attempts
            request_timeout (int): Request timeout in seconds
        """
        super().__init__(base_url=self._BASE_URL,
                         max_retry=max_retry,
                         request_timeout=request_timeout)

    async def get_client_name(self) -> str:
        """
        Get the name of the client.
        
        Returns:
            str: Name of the client (DEXSCREENER)
        """
        return "DEXSCREENER"

    async def get_onchain_stats(self, contract_address: str, chain: ChainEnum) -> OnchainCoinDataResponse:
        """
        Get on-chain statistics for a token.
        
        This method retrieves and aggregates:
        - Total liquidity across all pools
        - Weighted average market cap
        - Total trading volume in the last hour
        - Total number of trades in the last hour
        
        Args:
            contract_address (str): Token contract address
            chain (ChainEnum): Blockchain network
            
        Returns:
            OnchainCoinDataResponse: On-chain statistics including liquidity, market cap, trade count, and volume
            
        Raises:
            ServiceUnavailableError: If the service is unavailable or returns invalid data
        """
        endpoint = f"/token-pairs/v1/{self._CHAIN_DICT.get(chain)}/{contract_address}"
        data = await self._outer_request(endpoint=endpoint,
                                         method='GET')
        if not isinstance(data, list):
            raise ServiceUnavailableError()
        if len(data) == 0:
            return OnchainCoinDataResponse(liquidity=0,
                                           mcap=0,
                                           trade_count=0,
                                           volume=0)
        pool_structure = {
            'liquidity': dict,
            'fdv': int,
            'marketCap': int,
            'volume': dict,
            'txns': dict,
        }
        liquidity_structure = {
            'usd': float
        }
        volume_structure = {
            'h1': float
        }
        txns_structure = {
            'h1': dict
        }
        txn_structure = {
            'buys': int,
            'sells': int
        }
        total_liquidity = 0
        volumes = 0
        txns = 0
        m_caps = []
        for pool in data:
            if dict_type_check(pool, pool_structure):
                liquidity = pool['liquidity']
                if dict_type_check(liquidity, liquidity_structure):
                    m_caps.append((liquidity['usd'], pool['marketCap']))
                    total_liquidity += liquidity['usd']
                volume = pool['volume']
                if dict_type_check(volume, volume_structure):
                    volumes += volume['h1']
                transactions = pool['txns']
                if dict_type_check(transactions, txns_structure):
                    h1 = transactions['h1']
                    if dict_type_check(h1, txn_structure):
                        txns += h1['buys']
                        txns += h1['sells']
        average_mcap = 0
        for mcap in m_caps:
            average_mcap += (mcap[0] / total_liquidity) * mcap[1]
        return OnchainCoinDataResponse(liquidity=int(total_liquidity),
                                       mcap=int(average_mcap),
                                       trade_count=txns,
                                       volume=int(volumes))
