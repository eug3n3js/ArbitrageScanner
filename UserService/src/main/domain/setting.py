from sqlalchemy import ForeignKey
from sqlalchemy.orm import mapped_column, Mapped

from ..domain import Base


class Setting(Base):
    """Setting model.
    
    This class defines the Setting model.
    
    Attributes:
        name (str): The name of the setting
        min_cex_volume (int): The minimum CEX volume
        min_onchain_volume (int): The minimum onchain volume
        min_onchain_liquidity (int): The minimum onchain liquidity
        min_onchain_trades (int): The minimum onchain trades
        min_mcap (int): The minimum market cap
        min_spread (float): The minimum spread
        user_id (int): The user ID
        is_main (bool): Whether the setting is the main setting 
    """
    __tablename__ = "settings"
    name: Mapped[str]
    min_cex_volume: Mapped[int]
    min_onchain_volume: Mapped[int]
    min_onchain_liquidity: Mapped[int]
    min_onchain_trades: Mapped[int]
    min_mcap: Mapped[int]
    min_spread: Mapped[float]
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    is_main: Mapped[bool] = mapped_column(default=False)


