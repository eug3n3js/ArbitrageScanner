from fastapi import APIRouter, Depends

from ..dto import SettingUpdate, SettingCreate
from ..services.user_service import UserService
from ..utils.auth_utils import get_payload_access_token

router = APIRouter(prefix="/user")


@router.post("/setting")
async def create_setting(setting: SettingCreate,
                         payload: dict = Depends(get_payload_access_token),
                         user_service: UserService = Depends(UserService.get_instance)):
    """Create a new setting.
    
    This endpoint creates a new setting.
    
    Args:
        setting (SettingCreate): The setting to create  
        payload (dict): The payload of the access token
        user_service (UserService): The user service
        
    """

    await user_service.create_setting(payload=payload,
                                      setting=setting)


@router.get("/setting")
async def get_settings(payload: dict = Depends(get_payload_access_token),
                       user_service: UserService = Depends(UserService.get_instance)):
    """Get all settings.
    
    This endpoint gets all settings.
    
    Args:
        payload (dict): The payload of the access token     
        user_service (UserService): The user service
        
    Returns:
        List[Setting]: The list of settings
    """ 
    return await user_service.get_settings(payload)


@router.put("/setting")
async def update_setting(setting: SettingUpdate,
                         payload: dict = Depends(get_payload_access_token),
                         user_service: UserService = Depends(UserService.get_instance)):
    """Update a setting.
    
    This endpoint updates a setting.
    
    Args:
        setting (SettingUpdate): The setting to update
        payload (dict): The payload of the access token
        user_service (UserService): The user service
        
    """
    await user_service.update_setting(payload=payload,
                                      setting=setting)


@router.delete("/setting/{setting_id}")
async def delete_setting(setting_id: int,
                         payload: dict = Depends(get_payload_access_token),
                         user_service: UserService = Depends(UserService.get_instance)):
    """Delete a setting.
    
    This endpoint deletes a setting.
    
    Args:
        setting_id (int): The ID of the setting to delete
        payload (dict): The payload of the access token
        user_service (UserService): The user service

    """
    await user_service.delete_setting(payload=payload,
                                      setting_id=setting_id)


@router.post("/setting/run")
async def push_main_setting(payload: dict = Depends(get_payload_access_token),
                            user_service: UserService = Depends(UserService.get_instance)):
    """Push the primary setting.
    
    This endpoint pushes the primary setting.
    
    Args:
        payload (dict): The payload of the access token
        user_service (UserService): The user service
    """
    await user_service.push_primary_setting(payload)


@router.post("/setting/{setting_id}")
async def setup_main_setting(setting_id: int,
                             payload: dict = Depends(get_payload_access_token),
                             user_service: UserService = Depends(UserService.get_instance)):
    """Setup the primary setting.
    
    This endpoint setups the primary setting.
    
    Args:
        setting_id (int): The ID of the setting to setup
        payload (dict): The payload of the access token
        user_service (UserService): The user service
    """
    await user_service.set_primary_setting(payload=payload,
                                           setting_id=setting_id)
