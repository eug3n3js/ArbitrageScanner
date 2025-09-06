from pydantic import BaseModel


class DexSwapSimulationInput(BaseModel):
    """Dex swap simulation input.
    
    This class defines the input for the dex swap simulation.
    
    Attributes:
        chain (str): The chain
        ca (str): The coin
        side (str): The side
        amount (float): The amount
    """ 
    chain: str
    ca: str
    side: str
    amount: float


class DexSwapSimulationResponse(BaseModel):
    """Dex swap simulation response.
    
    This class defines the response for the dex swap simulation.
    
    Attributes:
        out_amount (float): The out amount
        fee_usdc (float): The fee in USDC
    """
    out_amount: float
    fee_usdc: float
