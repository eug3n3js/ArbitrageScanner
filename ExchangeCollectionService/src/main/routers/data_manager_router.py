from fastapi import APIRouter, Depends

from ..domain.request_dto import CexDataInput, OnchainDataInput, SwapSimulationInput
from ..managers.data_manager import DataManager

router = APIRouter()


@router.post("/recentVol")
async def get_recent_volume(body: CexDataInput,
                            data_manager: DataManager = Depends(DataManager.get_instance)):
    """
    Get recent trading volume data from a centralized exchange.
    
    Args:
        body (CexDataInput): Input data containing exchange and coin information
        data_manager (DataManager): Data manager instance for handling the request
        
    Returns:
        dict: Recent volume data for the specified exchange and coin
    """
    return await data_manager.get_cex_recent_volume(body=body)


@router.post("/orderBook")
async def get_order_book(body: CexDataInput,
                         data_manager: DataManager = Depends(DataManager.get_instance)):
    """
    Get order book data from a centralized exchange.
    
    Args:
        body (CexDataInput): Input data containing exchange and coin information
        data_manager (DataManager): Data manager instance for handling the request
        
    Returns:
        dict: Order book data for the specified exchange and coin
    """
    return await data_manager.get_cex_orderbook(body)


@router.post("/onchainStats")
async def get_onchain_statistics(body: OnchainDataInput,
                                 data_manager: DataManager = Depends(DataManager.get_instance)):
    """
    Get on-chain statistics for a specific token.
    
    Args:
        body (OnchainDataInput): Input data containing chain and contract address information
        data_manager (DataManager): Data manager instance for handling the request
        
    Returns:
        dict: On-chain statistics for the specified token
    """
    return await data_manager.get_onchain_coin_statistics(body)


@router.post("/swapSimulation")
async def get_swap_simulation(body: SwapSimulationInput,
                              data_manager: DataManager = Depends(DataManager.get_instance)):
    """
    Simulate a token swap operation.
    
    Args:
        body (SwapSimulationInput): Input data containing swap parameters
        data_manager (DataManager): Data manager instance for handling the request
        
    Returns:
        dict: Simulation results for the specified swap operation
    """
    return await data_manager.get_swap_simulation(body)
