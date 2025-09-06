from enum import Enum


class SideEnum(Enum):
    """Side enum.
    
    This enum defines the side of the order.
    
    Attributes:
        BUY (str): The buy side
        SELL (str): The sell side
    """
    BUY = "BUY"
    SELL = "SELL"
