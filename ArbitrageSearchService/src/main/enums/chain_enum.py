from enum import Enum
from pydantic import BaseModel
from ..enums.dex_enum import DecentralizedExchangeEnum


class ChainInfo(BaseModel):
    """
    Supported blockchain networks.
    
    Values:
        ETHEREUM: Ethereum network
        BSC: Binance Smart Chain
        BASE: Base network
        SOLANA: Solana network
    
    Each value contains ChainInfo with:
        name (str): Network name
        supported_dex (DecentralizedExchangeEnum): Supported DEX
        average_block_time (float): Average block time in seconds
    """
    name: str
    supported_dex: DecentralizedExchangeEnum
    average_block_time: float


class ChainEnum(Enum):
    ETHEREUM = ChainInfo(
        name="ETHEREUM",
        supported_dex=DecentralizedExchangeEnum.ODOS,
        average_block_time=12
    )

    BSC = ChainInfo(
        name="BSC",
        supported_dex=DecentralizedExchangeEnum.ODOS,
        average_block_time=3
    )

    BASE = ChainInfo(
        name="BASE",
        supported_dex=DecentralizedExchangeEnum.ODOS,
        average_block_time=3
    )

    SOLANA = ChainInfo(
        name="SOLANA",
        supported_dex=DecentralizedExchangeEnum.JUPITER,
        average_block_time=0.4
    )
