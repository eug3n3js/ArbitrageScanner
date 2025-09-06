from enum import Enum


class DirectionEnum(Enum):
    """
    Trading direction for arbitrage opportunities.
    
    Values:
        DEX_CEX: Trading from DEX to CEX
        CEX_DEX: Trading from CEX to DEX
    """
    CEX_DEX = "CEX -> DEX"
    DEX_CEX = "DEX -> CEX"
