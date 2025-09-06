from enum import Enum


class CentralizedExchangeEnum(Enum):
    """
    Supported centralized exchanges.
    
    Values:
        MEXC: MEXC exchange
        BITGET: Bitget exchange
        KUCOIN: KuCoin exchange
    """
    MEXC = "MEXC"
    BITGET = "BITGET"
    KUCOIN = "KUCOIN"
