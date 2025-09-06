from enum import Enum


class CentralizedExchangeEnum(Enum):
    """
    Enumeration of supported centralized exchanges.
    
    Supported exchanges:
    - MEXC: MEXC Global
    - BITGET: Bitget
    - KUCOIN: KuCoin
    """
    MEXC = "MEXC"
    BITGET = "BITGET"
    KUCOIN = "KUCOIN"
