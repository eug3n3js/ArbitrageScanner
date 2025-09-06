from pydantic import BaseModel, field_serializer
from ..enums import CentralizedExchangeEnum, ChainEnum


class CexCoin(BaseModel):
    """
    Model representing a cryptocurrency on a centralized exchange.
    
    Attributes:
        name (str): Name or symbol of the coin
        cex (CentralizedExchangeEnum): Exchange where the coin is listed
        min_confirmation (int): Minimum number of confirmations required for deposits
        withdraw_fee (float): Fee for withdrawing the coin
        taker_fee (float): Fee for taking orders on the exchange
    """
    name: str
    cex: CentralizedExchangeEnum
    min_confirmation: int
    withdraw_fee: float
    taker_fee: float

    @field_serializer("cex")
    def serialize_enum(self, value: CentralizedExchangeEnum) -> str:
        return value.name


class ChainCoin(BaseModel):
    """
    Model representing a token on a blockchain.
    
    Attributes:
        address (str): Contract address of the token
        chain (ChainEnum): Blockchain network where the token exists
        centralized_exchange (list[CexCoin]): List of centralized exchanges where the token is listed
    """
    address: str
    chain: ChainEnum
    centralized_exchange: list[CexCoin]

    @field_serializer("chain")
    def serialize_enum(self, value: ChainEnum) -> str:
        return value.name
