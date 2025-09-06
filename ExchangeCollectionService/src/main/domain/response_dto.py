from pydantic import BaseModel


class VolumeResponse(BaseModel):
    """
    Response model for volume data.
    
    Attributes:
        volume (int): Trading volume in base units
    """
    volume: int


class OnchainCoinDataResponse(BaseModel):
    """
    Response model for on-chain token statistics.
    
    Attributes:
        liquidity (int): Total liquidity in base units
        mcap (int): Market capitalization in base units
        trade_count (int): Number of trades
        volume (int): Trading volume in base units
    """
    liquidity: int
    mcap: int
    trade_count: int
    volume: int


class OrderBookResponse(BaseModel):
    """
    Response model for order book data.
    
    Attributes:
        bids (list[list[float, float]]): List of bid orders, each containing [price, amount]
        asks (list[list[float, float]]): List of ask orders, each containing [price, amount]
    """
    bids: list[list[float, float]]
    asks: list[list[float, float]]


class SwapSimulationResponse(BaseModel):
    """
    Response model for swap simulation results.
    
    Attributes:
        out_amount (float): Expected output amount
        fee_usdc (float): Fee in USDC
    """
    out_amount: float
    fee_usdc: float
