from ..clients import RedisClient
from ..dto import SettingBase, SettingUpdate, SettingCreate
from ..exceptions import EntityNotExistException, NotAllowedAccessException
from ..persistence.setting import SettingDb
from ..utils.helpers import convert_settings_to_model


class UserService:
    """User service implementing singleton pattern.
    
    Handles user settings and preferences management.
    
    """
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(UserService, cls).__new__(cls)
        return cls._instance

    def __init__(self,
                 setting_db: SettingDb,
                 redis_client: RedisClient):
        """Initializes UserService instance.
        
        Args:
            setting_db (SettingDb): Settings database instance
            redis_client (RedisClient): Redis client instance
        """
        if not hasattr(self, '_initialized'):
            self.setting_db = setting_db
            self.redis_client = redis_client
            self._initialized = True

    @classmethod
    def initialize(cls,
                   setting_db: SettingDb,
                   redis_client: RedisClient):
        """Initializes UserService singleton instance.
        
        Args:
            setting_db (SettingDb): Settings database instance
            redis_client (RedisClient): Redis client instance
            
        Raises:
            RuntimeError: If service is already initialized
        """
        if cls._instance:
            raise RuntimeError("UserService is already initialized. Use get_instance() to access it.")
        instance = cls.__new__(cls)
        instance.__init__(setting_db=setting_db,
                          redis_client=redis_client)

    @classmethod
    def get_instance(cls) -> 'UserService':
        """Gets singleton instance.
        
        Returns:
            UserService: Singleton instance
            
        Raises:
            RuntimeError: If service is not initialized
        """
        if not cls._instance:
            raise RuntimeError("UserService has not been initialized. Call initialize() first.")
        return cls._instance

    async def get_settings(self, payload: dict) -> list[SettingBase]:
        """Gets all settings for user.
        
        Args:
            payload (dict): JWT token payload
            
        Returns:
            list[SettingBase]: List of user settings
        """
        raw_settings_list = await self.setting_db.get_all_settings(int(payload["sub"]))
        return [convert_settings_to_model(setting) for setting in raw_settings_list]

    async def delete_setting(self, payload: dict, setting_id: int):
        """Deletes user setting.
        
        Args:
            payload (dict): JWT token payload
            setting_id (int): Setting ID
            
        Raises:
            EntityNotExistException: If setting not found
            NotAllowedAccessException: If user has no access
        """
        await self._check_user_access(setting_id=setting_id,
                                      user_id=int(payload["sub"]))
        await self.setting_db.delete_setting(setting_id=setting_id)

    async def update_setting(self, payload: dict, setting: SettingUpdate):
        """Updates user setting.
        
        Args:
            payload (dict): JWT token payload
            setting (SettingUpdate): Updated setting data
            
        Raises:
            EntityNotExistException: If setting not found
            NotAllowedAccessException: If user has no access
        """
        await self._check_user_access(setting_id=setting.id,
                                      user_id=int(payload["sub"]))
        await self.setting_db.update_setting(setting)

    async def create_setting(self, payload: dict, setting: SettingCreate):
        """Creates new user setting.
        
        Args:
            payload (dict): JWT token payload
            setting (SettingCreate): New setting data
        """
        await self.setting_db.create_setting(setting=setting,
                                             user_id=int(payload["sub"]))

    async def set_primary_setting(self, payload: dict, setting_id: int):
        """Sets primary setting for user.
        
        Args:
            payload (dict): JWT token payload
            setting_id (int): Setting ID
            
        Raises:
            EntityNotExistException: If setting not found
            NotAllowedAccessException: If user has no access
        """
        await self._check_user_access(setting_id=setting_id,
                                      user_id=int(payload["sub"]))
        await self.setting_db.set_primary_setting(setting_id=setting_id,
                                                  user_id=int(payload["sub"]))

    async def push_primary_setting(self, payload: dict):
        """Pushes primary setting to cache.
        
        Args:
            payload (dict): JWT token payload
            
        Raises:
            EntityNotExistException: If primary setting not configured
        """
        setting = await self.setting_db.get_primary_setting(int(payload["sub"]))
        if not setting:
            raise EntityNotExistException("Not configured main settings")
        await self.redis_client.save_setting(setting=convert_settings_to_model(setting),
                                             user_id=payload["sub"],
                                             ttl=900)

    async def _check_user_access(self, setting_id: int, user_id: int):
        setting = await self.setting_db.get_setting(setting_id)
        if not setting:
            raise EntityNotExistException("Setting with given id does not exists")
        if setting.user_id != user_id:
            raise NotAllowedAccessException("Forbidden access to foreign entity")
