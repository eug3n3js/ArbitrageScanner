from enum import Enum
from pydantic import BaseModel
from .cex_enum import CentralizedExchangeEnum
from .dex_enum import DecentralizedExchangeEnum


class ChainInfo(BaseModel):
    """
    Information about a blockchain network.
    
    Attributes:
        name (str): Name of the blockchain network
        usdt_address (str): USDT contract address on the network
        exchange_names (dict[CentralizedExchangeEnum, str]): Mapping of exchange names to their network identifiers
        supported_dex (DecentralizedExchangeEnum): Supported DEX on the network
    """
    name: str
    usdt_address: str
    exchange_names: dict[CentralizedExchangeEnum, str]
    supported_dex: DecentralizedExchangeEnum


class ChainEnum(Enum):
    """
    Enumeration of supported blockchain networks.
    
    Each network is configured with:
    - USDT contract address
    - Exchange-specific network identifiers
    - Supported DEX
    """
    ETHEREUM = ChainInfo(
        name="ETHEREUM",
        usdt_address="0xdAC17F958D2ee523a2206206994597C13D831ec7",
        exchange_names={
            CentralizedExchangeEnum.MEXC: "ETH",
            CentralizedExchangeEnum.BITGET: "ERC20",
            CentralizedExchangeEnum.KUCOIN: "ERC20"
        },
        supported_dex=DecentralizedExchangeEnum.ODOS
    )
    
    BSC = ChainInfo(
        name="BSC",
        usdt_address="0x55d398326f99059fF775485246999027B3197955",
        exchange_names={
            CentralizedExchangeEnum.MEXC: "BSC",
            CentralizedExchangeEnum.BITGET: "BEP20",
            CentralizedExchangeEnum.KUCOIN: "BEP20"
        },
        supported_dex=DecentralizedExchangeEnum.ODOS
    )

    BASE = ChainInfo(
        name="BASE",
        usdt_address="0x50c5725949A6F0c72E6C4a641F24049A917DB0Cb",
        exchange_names={
            CentralizedExchangeEnum.MEXC: "BASE",
            CentralizedExchangeEnum.BITGET: "BASE",
            CentralizedExchangeEnum.KUCOIN: "Base"
        },
        supported_dex=DecentralizedExchangeEnum.ODOS
    )
    
    SOLANA = ChainInfo(
        name="SOLANA",
        usdt_address="Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB",
        exchange_names={
            CentralizedExchangeEnum.MEXC: "SOL",
            CentralizedExchangeEnum.BITGET: "SOL",
            CentralizedExchangeEnum.KUCOIN: "SOL"
        },
        supported_dex=DecentralizedExchangeEnum.JUPITER
    )
