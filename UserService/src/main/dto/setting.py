from pydantic import BaseModel


class SettingCreate(BaseModel):
    """Setting create.
    
    This class defines the create for the setting.
    
    Attributes:
        name (str): The name
        min_cex_volume (int): The minimum cex volume
        min_onchain_volume (int): The minimum onchain volume
        min_onchain_liquidity (int): The minimum onchain liquidity
        min_onchain_trades (int): The minimum onchain trades
        min_mcap (int): The minimum mcap
        min_spread (float): The minimum spread
    """
    name: str
    min_cex_volume: int
    min_onchain_volume: int
    min_onchain_liquidity: int
    min_onchain_trades: int
    min_mcap: int
    min_spread: float


class SettingUpdate(BaseModel):
    """Setting update.
    
    This class defines the update for the setting.
    
    Attributes:
        id (int): The id
        name (str): The name
        min_cex_volume (int): The minimum cex volume
        min_onchain_volume (int): The minimum onchain volume
        min_onchain_liquidity (int): The minimum onchain liquidity
        min_onchain_trades (int): The minimum onchain trades
        min_mcap (int): The minimum mcap
        min_spread (float): The minimum spread
    """
    id: int
    name: str = None
    min_cex_volume: int = None
    min_onchain_volume: int = None
    min_onchain_liquidity: int = None
    min_onchain_trades: int = None
    min_mcap: int = None    
    min_spread: float = None


class SettingBase(SettingCreate):
    """Setting base.
    
    This class defines the base for the setting.
    
    Attributes:
        id (int): The id
        is_main (bool): The is main
    """
    id: int
    is_main: bool

