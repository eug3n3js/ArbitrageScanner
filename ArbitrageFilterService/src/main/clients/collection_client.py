from typing import Optional
from aiohttp import ClientConnectionError, ServerTimeoutError, ClientSession
from ..domain.dto import OnchainCoinData, Volume


class CollectionClient:
    """
    Client for interacting with the Collection service.
    """
    
    def __init__(self, base_url: str):
        """
        Initializes the Collection service client.
        
        Args:
            base_url (str): Base URL for the Collection service API
            
        Note:
            Creates a new aiohttp ClientSession for making HTTP requests
        """
        self._base_url = base_url
        self._session = ClientSession()

    async def get_onchain_stats(self, ca: str, chain: str) -> Optional[OnchainCoinData]:
        """
        Retrieves onchain statistics from the Collection service.
        
        Args:
            ca (str): Contract address
            chain (str): Blockchain network identifier
            
        Returns:
            Optional[OnchainCoinData]: Onchain statistics if request successful, None otherwise
            
        Note:
            Returns None if the request fails or if the service is unavailable
        """
        endpoint = "/onchainStats"
        body = {
            'chain': chain,
            'ca': ca
        }
        response = await self._request(endpoint=endpoint,
                                       method="POST",
                                       json=body)
        if response:
            return OnchainCoinData(**response)
        return None

    async def get_exchange_volume(self, coin: str, cex: str) -> Optional[Volume]:
        """
        Retrieves exchange volume data from the Collection service.
        
        Args:
            coin (str): Coin symbol
            cex (str): Centralized exchange identifier
            
        Returns:
            Optional[Volume]: Volume data if request successful, None otherwise
            
        Note:
            Returns None if the request fails or if the service is unavailable
        """
        endpoint = "/recentVol"
        body = {
            'coin': coin,
            'cex': cex
        }
        response = await self._request(endpoint=endpoint,
                                       method="POST",
                                       json=body)
        if response:
            return Volume(**response)
        return None

    async def _request(self,
                       endpoint: str,
                       method: str,
                       **kwargs):
        try:
            async with self._session.request(method, f"{self._base_url}{endpoint}", **kwargs) as response:
                if response.status == 200:
                    return await response.json()
                return None
        except (ClientConnectionError, ServerTimeoutError) as e:
            return None
