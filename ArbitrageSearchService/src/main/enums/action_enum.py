from enum import Enum


class ActionEnum(Enum):
    """
    Types of events that can trigger updates.
    
    Values:
        UPDATE_COINS: Update coin information
        UPDATE_PRICES: Update price information
    """
    UPDATE_COINS = "UPDATE_COINS"
    UPDATE_PRICES = "UPDATE_PRICES"

