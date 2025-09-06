from pydantic import BaseModel
from ..enums import ChainEnum, CentralizedExchangeEnum


class CexCoin(BaseModel):
    """
    Represents a coin on a centralized exchange.
    
    Attributes:
        name (str): Name of the coin
        cex (CentralizedExchangeEnum): Exchange where the coin is listed
        min_confirmation (int): Minimum number of confirmations required
        withdraw_fee (float): Fee for withdrawing the coin
        taker_fee (float): Fee for taking orders on the exchange
    """
    name: str
    cex: CentralizedExchangeEnum
    min_confirmation: int
    withdraw_fee: float
    taker_fee: float


class ChainCoin(BaseModel):
    """
    Represents a coin on a blockchain.
    
    Attributes:
        address (str): Smart contract address of the coin
        chain (ChainEnum): Blockchain network
        centralized_exchange (list[CexCoin]): List of CEX listings for this coin
    """
    address: str
    chain: ChainEnum
    centralized_exchange: list[CexCoin]
