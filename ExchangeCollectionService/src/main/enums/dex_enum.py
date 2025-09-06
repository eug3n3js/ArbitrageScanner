from enum import Enum


class DecentralizedExchangeEnum(Enum):
    """
    Enumeration of supported decentralized exchanges.
    
    Supported DEX:
    - JUPITER: Jupiter DEX (Solana)
    - ODOS: Odos Protocol (Ethereum, BSC, Base)
    """
    JUPITER = "JUPITER"
    ODOS = "ODOS"
