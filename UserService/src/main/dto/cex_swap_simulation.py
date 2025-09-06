from pydantic import BaseModel, confloat


class CexSwapSimulationInput(BaseModel):
    """Cex swap simulation input.
    
    This class defines the input for the cex swap simulation.
    
    Attributes:
        cex (str): The cex
        coin (str): The coin
        side (str): The side
        amount (confloat): The amount
    """
    cex: str
    coin: str
    side: str
    amount: confloat(gt=0)


class OrderBook(BaseModel):
    """Order book.
    
    This class defines the order book.
    
    Attributes:
        bids (list[list[float, float]]): The bids
        asks (list[list[float, float]]): The asks
    """
    bids: list[list[float, float]]
    asks: list[list[float, float]]


class CexSwapSimulationResponse(BaseModel):
    """Cex swap simulation response.
    
    This class defines the response for the cex swap simulation.
    
    Attributes:
        out_amount (float): The out amount
    """
    out_amount: float
