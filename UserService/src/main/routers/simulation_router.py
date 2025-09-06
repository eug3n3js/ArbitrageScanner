from fastapi import APIRouter, Depends

from ..dto import CexSwapSimulationInput, DexSwapSimulationInput
from ..services.simulation_service import SimulationService
from ..utils.auth_utils import get_payload_access_token
from ..utils.rate_limiter import RateLimiter

router = APIRouter(prefix="/swap")


@router.post("/dex")
async def simulate_dex_swap(swap_data: DexSwapSimulationInput,
                            payload: dict = Depends(get_payload_access_token),
                            simulation_service: SimulationService = Depends(SimulationService.get_instance),
                            rate_limiter: RateLimiter = Depends(RateLimiter.get_instance)):
    """Simulate a DEX swap.
    
    This endpoint simulates a DEX swap.
    
    Args:
        swap_data (DexSwapSimulationInput): The swap data   
        payload (dict): The payload of the access token
        simulation_service (SimulationService): The simulation service
        rate_limiter (RateLimiter): The rate limiter
        
    Returns:
        DexSwapSimulationResponse: The swap simulation response
    """
    await rate_limiter.check_timeout(int(payload["sub"]), "/swap/dex")
    return await simulation_service.simulate_dex_swap(swap_data)


@router.post("/cex")
async def simulate_cex_swap(swap_data: CexSwapSimulationInput,
                            payload: dict = Depends(get_payload_access_token),
                            simulation_service: SimulationService = Depends(SimulationService.get_instance),
                            rate_limiter: RateLimiter = Depends(RateLimiter.get_instance)):
    """Simulate a CEX swap.
    
    This endpoint simulates a CEX swap.
    
    Args:
        swap_data (CexSwapSimulationInput): The swap data   
        payload (dict): The payload of the access token
        simulation_service (SimulationService): The simulation service
        rate_limiter (RateLimiter): The rate limiter
        
    Returns:
        CexSwapSimulationResponse: The swap simulation response
    """
    await rate_limiter.check_timeout(int(payload["sub"]), "/swap/cex")
    return await simulation_service.simulate_cex_swap(swap_data)
