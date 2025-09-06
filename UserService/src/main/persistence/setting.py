from typing import Optional

from sqlalchemy import select, Result

from ..domain import Setting
from ..dto.setting import SettingCreate, SettingUpdate
from ..utils.db_helper import DatabaseHelper
from ..utils.helpers import db_connection_error_handler


class SettingDb:
    """Setting database.
    
    This class defines the Setting database.
    
    Attributes:
        db_helper (DatabaseHelper): The database helper
    """
    def __init__(self,
                 db_helper: DatabaseHelper):
        """Initialize the Setting database.
        
        Args:
            db_helper (DatabaseHelper): The database helper
        """
        self.db_helper = db_helper

    @db_connection_error_handler
    async def create_setting(self, setting: SettingCreate, user_id: int) -> Setting:
        """Create a new setting.
        
        Args:
            setting (SettingCreate): The setting to create
            user_id (int): The user ID
            
        Returns:
            Setting: The created setting
        """
        async for session in self.db_helper.session_dependency():
            setting = Setting(**setting.model_dump())
            setting.user_id = user_id
            session.add(setting)
            await session.commit()
            await session.refresh(setting)
            return setting

    @db_connection_error_handler
    async def update_setting(self, setting: SettingUpdate):
        """Update a setting.
        
        Args:
            setting (SettingUpdate): The setting to update
        """
        async for session in self.db_helper.session_dependency():
            stored_settings = await session.get(Setting, setting.id)
            for name, value in setting.model_dump(exclude_unset=True).items():
                setattr(stored_settings, name, value)
            await session.commit()

    @db_connection_error_handler
    async def delete_setting(self, setting_id: int):
        """Delete a setting.
        
        Args:
            setting_id (int): The ID of the setting to delete
        """
        async for session in self.db_helper.session_dependency():
            stored_settings = await session.get(Setting, setting_id)
            await session.delete(stored_settings)
            await session.commit()

    @db_connection_error_handler
    async def set_primary_setting(self, setting_id: int, user_id: int):
        """Set the primary setting.
        
        Args:
            setting_id (int): The ID of the setting to set as primary
            user_id (int): The user ID
        """
        async for session in self.db_helper.session_dependency():
            stmt = select(Setting).where(Setting.user_id == user_id).where(Setting.is_main)
            result: Result = await session.execute(stmt)
            curr_main = result.scalar_one_or_none()
            if curr_main:
                curr_main.is_main = False
            new_main = await session.get(Setting, setting_id)
            new_main.is_main = True
            await session.commit()

    @db_connection_error_handler
    async def get_all_settings(self, user_id: int) -> list[Setting]:
        """Get all settings.
        
        Args:
            user_id (int): The user ID
            
        Returns:
            list[Setting]: The list of settings
        """
        async for session in self.db_helper.session_dependency():
            stmt = select(Setting).where(Setting.user_id == user_id)
            result: Result = await session.execute(stmt)
            return list(result.scalars().all())

    @db_connection_error_handler
    async def get_primary_setting(self, user_id: int) -> Optional[Setting]:
        """Get the primary setting.
        
        Args:
            user_id (int): The user ID
            
        Returns:
            Optional[Setting]: The primary setting
        """
        async for session in self.db_helper.session_dependency():
            stmt = select(Setting).where(Setting.user_id == user_id).where(Setting.is_main)
            result: Result = await session.execute(stmt)
            return result.scalar_one_or_none()

    @db_connection_error_handler
    async def get_setting(self, setting_id: int) -> Optional[Setting]:
        """Get a setting.
        
        Args:
            setting_id (int): The ID of the setting to get
            
        Returns:
            Optional[Setting]: The setting
        """
        async for session in self.db_helper.session_dependency():
            stmt = select(Setting).where(Setting.id == setting_id)
            result: Result = await session.execute(stmt)
            return result.scalar_one_or_none()
