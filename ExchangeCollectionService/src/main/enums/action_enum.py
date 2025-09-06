from enum import Enum


class ActionEnum(Enum):
    """
    Enumeration of action types.
    
    Supported actions:
    - UPDATE_COINS: Update coin information
    - UPDATE_PRICES: Update price information
    """
    UPDATE_COINS = "UPDATE_COINS"
    UPDATE_PRICES = "UPDATE_PRICES"
