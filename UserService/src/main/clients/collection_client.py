from aiohttp import ClientSession
from fastapi import HTTPException

from ..dto import OrderBook, DexSwapSimulationInput, DexSwapSimulationResponse
from ..exceptions import EntityUnprocessableException, IncorrectDataException, ServiceUnavailableException


class CollectionClient:
    """Collection client.
    
    This class defines the Collection client.
    
    Attributes:
        base_url (str): The base URL of the collection
    """
    def __init__(self, base_url: str):
        """Initialize the Collection client.
        
        Args:
            base_url (str): The base URL of the collection
        """
        self._base_url = base_url
        self._session = ClientSession()

    async def get_cex_order_book(self, coin: str, cex: str) -> OrderBook:
        """Get the CEX order book.
        
        Args:
            coin (str): The coin to get the order book for
            cex (str): The CEX to get the order book for
            
        Returns:
            OrderBook: The order book for the coin and CEX
        """
        endpoint = "/orderBook"
        body = {
            'cex': cex,
            'coin': coin
        }
        response = await self._request(endpoint=endpoint,
                                       method="POST",
                                       json=body)
        return OrderBook(**response)

    async def get_swap_simulation(self, body: DexSwapSimulationInput) -> DexSwapSimulationResponse:
        """Get the swap simulation.
        
        Args:
            body (DexSwapSimulationInput): The body of the request
            
        Returns:
            DexSwapSimulationResponse: The swap simulation response
        """
        endpoint = "/swapSimulation"
        response = await self._request(endpoint=endpoint,
                                       method="POST",
                                       json=body.model_dump())
        return DexSwapSimulationResponse(**response)

    async def _request(self,
                       endpoint: str,
                       method: str,
                       **kwargs):
        try:
            async with self._session.request(method, f"{self._base_url}{endpoint}", **kwargs) as response:
                if response.status == 400:
                    raise IncorrectDataException(await response.text())
                if response.status == 422:
                    raise EntityUnprocessableException(await response.json())
                if response.status == 500 or response.status == 503:
                    raise ServiceUnavailableException()
                response.raise_for_status()
                return await response.json()
        except HTTPException as e:
            raise e
        except Exception:
            raise ServiceUnavailableException()
