from pydantic import BaseModel


class UserSettings(BaseModel):
    """
    User preferences for filtering arbitrage opportunities.
    
    Attributes:
        min_cex_volume (int): Minimum required volume on centralized exchanges
        min_onchain_liquidity (int): Minimum required onchain liquidity
        min_mcap (int): Minimum market capitalization
        min_spread (float): Minimum required spread for opportunities
        min_onchain_trades (int): Minimum number of onchain trades
        min_onchain_volume (int): Minimum onchain trading volume
    """
    min_cex_volume: int
    min_onchain_liquidity: int
    min_mcap: int
    min_spread: float
    min_onchain_trades: int
    min_onchain_volume: int


class Volume(BaseModel):
    """
    Volume data model for trading volume information CEX.
    
    Attributes:
        volume (int): Trading volume value
    """
    volume: int


class OnchainCoinData(BaseModel):
    """
    Onchain statistics for a specific coin.
    
    Attributes:
        liquidity (int): Total liquidity in the pool
        mcap (int): Market capitalization
        volume (int): Trading volume
        trade_count (int): Number of trades
    """
    liquidity: int
    mcap: int
    volume: int
    trade_count: int


class ArbitrageOpportunity(BaseModel):
    """
    Represents a single arbitrage opportunity between CEX and DEX.
    
    Attributes:
        cex (str): Centralized exchange identifier
        direction (str): Trading direction (e.g., "buy" or "sell")
        name (str): Coin name
        spread (float): Price spread percentage
        price (float): Current price
        withdraw_fee (float): Fee for withdrawing from exchange
        deposit_time (float): Estimated deposit time
        volume (Volume, optional): Trading volume information
    """
    cex: str
    direction: str
    name: str
    spread: float
    price: float
    withdraw_fee: float
    deposit_time: float
    volume: Volume = None


class ArbitrageOpportunities(BaseModel):
    """
    Collection of arbitrage opportunities for a specific coin.
    
    Attributes:
        coin_contract (str): Smart contract address of the coin
        chain (str): Blockchain network identifier
        dex (str): Decentralized exchange identifier
        price (float): Current price on DEX
        onchain_coin_data (OnchainCoinData, optional): Onchain statistics
        cex_list (list[ArbitrageOpportunity]): List of opportunities on different CEXs
    """
    coin_contract: str
    chain: str
    dex: str
    price: float
    onchain_coin_data: OnchainCoinData = None
    cex_list: list[ArbitrageOpportunity]
