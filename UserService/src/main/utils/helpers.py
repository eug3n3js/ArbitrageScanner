from functools import wraps

from ..domain import Setting
from ..dto.setting import SettingBase
from ..exceptions import ServiceUnavailableException


def db_connection_error_handler(func):
    """Decorator for handling database connection errors.
    
    Args:
        func: Function to decorate
        
    Returns:
        wrapper: Decorated function
        
    Raises:
        ServiceUnavailableException: If database connection fails
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except OSError:
            raise ServiceUnavailableException()
    return wrapper


def convert_settings_to_model(setting: Setting) -> SettingBase:
    """Converts database setting to model.
    
    Args:
        setting: Database setting object
        
    Returns:
        SettingBase: Converted setting model
    """
    return SettingBase(id=setting.id,
                       name=setting.name,
                       min_cex_volume=setting.min_cex_volume,
                       min_onchain_volume=setting.min_onchain_volume,
                       min_onchain_liquidity=setting.min_onchain_liquidity,
                       min_onchain_trades=setting.min_onchain_trades,
                       min_mcap=setting.min_mcap,
                       min_spread=setting.min_spread,
                       is_main=setting.is_main)
