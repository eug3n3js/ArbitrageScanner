from enum import Enum


class SideEnum(Enum):
    """
    Enumeration of trade sides.
    
    Supported sides:
    - BUY: Buy operation
    - SELL: Sell operation
    """
    BUY = "BUY"
    SELL = "SELL"
