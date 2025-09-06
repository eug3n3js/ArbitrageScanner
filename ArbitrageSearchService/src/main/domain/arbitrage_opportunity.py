from pydantic import BaseModel, field_serializer

from ..enums import ChainEnum, DecentralizedExchangeEnum, CentralizedExchangeEnum, DirectionEnum


class ArbitrageOpportunity(BaseModel):
    """
    Represents a single arbitrage opportunity between exchanges.
    
    Attributes:
        cex (str): Centralized exchange name
        direction (DirectionEnum): Trading direction (DEX_CEX or CEX_DEX)
        name (str): Coin name
        spread (float): Potential profit spread
        price (float): Current price
        withdraw_fee (float): Withdrawal fee
        deposit_time (float): Estimated deposit time
    """
    cex: CentralizedExchangeEnum
    direction: DirectionEnum
    name: str
    spread: float
    price: float
    withdraw_fee: float
    deposit_time: float = None

    @field_serializer("cex")
    def serialize_cex_enum(self, value: CentralizedExchangeEnum) -> str:
        return value.name

    @field_serializer("direction")
    def serialize_dir_enum(self, value: DirectionEnum) -> str:
        return str(value.value)


class ArbitrageOpportunities(BaseModel):
    """
    Collection of arbitrage opportunities for a specific coin.
    
    Attributes:
        coin_contract (str): Coin contract address
        chain (str): Blockchain network
        dex (str): Decentralized exchange name
        price (float): Current DEX price
        cex_list (list[ArbitrageOpportunity]): List of opportunities with CEX exchanges
    """
    coin_contract: str
    chain: ChainEnum
    dex: DecentralizedExchangeEnum
    price: float
    cex_list: list[ArbitrageOpportunity]

    @field_serializer("chain")
    def serialize_chain_enum(self, value: ChainEnum) -> str:
        return value.name

    @field_serializer("dex")
    def serialize_dex_enum(self, value: DecentralizedExchangeEnum) -> str:
        return value.name
