import pytest
from unittest.mock import AsyncMock
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from src.main.services.user_service import UserService
from src.main.domain.setting import Setting
from src.main.dto.setting import SettingBase, SettingCreate, SettingUpdate
from src.main.exceptions import EntityNotExistException, NotAllowedAccessException
from src.main.utils.helpers import convert_settings_to_model


class TestUserService:
    @pytest.fixture(autouse=True)
    def reset_singleton(self):
        UserService._instance = None
        yield

    @pytest.fixture
    def setting_db(self):
        return AsyncMock()

    @pytest.fixture
    def redis_client(self):
        return AsyncMock()

    @pytest.fixture
    def user_service(self, setting_db, redis_client):
        UserService.initialize(
            setting_db=setting_db,
            redis_client=redis_client
        )
        return UserService.get_instance()

    @pytest.fixture
    def default_filter_data(self):
        return {
            "min_cex_volume": 1000,
            "min_onchain_volume": 1000,
            "min_onchain_liquidity": 100000,
            "min_onchain_trades": 10,
            "min_mcap": 1000000,
            "min_spread": 0.0001
        }

    @pytest.mark.asyncio
    async def test_get_settings(self, user_service, setting_db, default_filter_data):
        user_id = 1
        settings = [
            Setting(id=1, name="Setting1", is_main=True, user_id=user_id, **default_filter_data),
            Setting(id=2, name="Setting2", is_main=False, user_id=user_id, **default_filter_data)
        ]
        setting_db.get_all_settings.return_value = settings

        result = await user_service.get_settings({"sub": str(user_id)})

        assert len(result) == 2
        assert all(isinstance(s, SettingBase) for s in result)
        setting_db.get_all_settings.assert_called_once_with(user_id)

    @pytest.mark.asyncio
    async def test_create_setting(self, user_service, setting_db, default_filter_data):
        user_id = 1
        setting_create = SettingCreate(
            name="New Setting",
            is_main=True,
            **default_filter_data
        )

        await user_service.create_setting({"sub": str(user_id)}, setting_create)

        setting_db.create_setting.assert_called_once_with(
            setting=setting_create,
            user_id=user_id
        )

    @pytest.mark.asyncio
    async def test_delete_setting_success(self, user_service, setting_db, default_filter_data):
        user_id = 1
        setting_id = 1
        setting = Setting(
            id=setting_id,
            name="Test",
            is_main=True,
            user_id=user_id,
            **default_filter_data
        )
        setting_db.get_setting.return_value = setting

        await user_service.delete_setting({"sub": str(user_id)}, setting_id)

        setting_db.get_setting.assert_called_once_with(setting_id)
        setting_db.delete_setting.assert_called_once_with(setting_id=setting_id)

    @pytest.mark.asyncio
    async def test_delete_setting_not_exists(self, user_service, setting_db):
        setting_db.get_setting.return_value = None
        
        with pytest.raises(EntityNotExistException):
            await user_service.delete_setting({"sub": "1"}, 1)

    @pytest.mark.asyncio
    async def test_delete_setting_unauthorized(self, user_service, setting_db, default_filter_data):
        setting = Setting(
            id=1,
            name="Test",
            is_main=True,
            user_id=2,
            **default_filter_data
        )
        setting_db.get_setting.return_value = setting

        with pytest.raises(NotAllowedAccessException):
            await user_service.delete_setting({"sub": "1"}, 1)

    @pytest.mark.asyncio
    async def test_update_setting_success(self, user_service, setting_db, default_filter_data):
        user_id = 1
        setting_id = 1
        setting = Setting(
            id=setting_id,
            name="Test",
            is_main=True,
            user_id=user_id,
            **default_filter_data
        )
        setting_update = SettingUpdate(
            id=setting_id,
            name="Updated Setting",
            min_cex_volume=2000,
            min_onchain_volume=2000,
            min_onchain_liquidity=200000,
            min_onchain_trades=20,
            min_mcap=2000000,
            min_spread=0.0002
        )
        setting_db.get_setting.return_value = setting

        await user_service.update_setting({"sub": str(user_id)}, setting_update)

        setting_db.get_setting.assert_called_once_with(setting_id)
        setting_db.update_setting.assert_called_once_with(setting_update)

    @pytest.mark.asyncio
    async def test_update_setting_not_exists(self, user_service, setting_db):
        setting_db.get_setting.return_value = None
        setting_update = SettingUpdate(
            id=1,
            name="Updated Setting",
            min_cex_volume=2000,
            min_onchain_volume=2000,
            min_onchain_liquidity=200000,
            min_onchain_trades=20,
            min_mcap=2000000,
            min_spread=0.0002
        )

        with pytest.raises(EntityNotExistException):
            await user_service.update_setting({"sub": "1"}, setting_update)

    @pytest.mark.asyncio
    async def test_update_setting_unauthorized(self, user_service, setting_db, default_filter_data):
        setting = Setting(
            id=1,
            name="Test",
            is_main=True,
            user_id=2,
            **default_filter_data
        )
        setting_db.get_setting.return_value = setting
        setting_update = SettingUpdate(
            id=1,
            name="Updated Setting",
            min_cex_volume=2000,
            min_onchain_volume=2000,
            min_onchain_liquidity=200000,
            min_onchain_trades=20,
            min_mcap=2000000,
            min_spread=0.0002
        )

        with pytest.raises(NotAllowedAccessException):
            await user_service.update_setting({"sub": "1"}, setting_update)

    @pytest.mark.asyncio
    async def test_set_primary_setting_success(self, user_service, setting_db, default_filter_data):
        user_id = 1
        setting_id = 1
        setting = Setting(
            id=setting_id,
            name="Test",
            is_main=False,
            user_id=user_id,
            **default_filter_data
        )
        setting_db.get_setting.return_value = setting

        await user_service.set_primary_setting({"sub": str(user_id)}, setting_id)

        setting_db.get_setting.assert_called_once_with(setting_id)
        setting_db.set_primary_setting.assert_called_once_with(
            setting_id=setting_id,
            user_id=user_id
        )
        
    @pytest.mark.asyncio
    async def test_set_primary_setting_not_exists(self, user_service, setting_db):
        setting_db.get_setting.return_value = None

        with pytest.raises(EntityNotExistException):
            await user_service.set_primary_setting({"sub": "1"}, 1)

    @pytest.mark.asyncio
    async def test_push_primary_setting_success(self, user_service, setting_db, redis_client, default_filter_data):
        user_id = 1
        setting = Setting(
            id=1,
            name="Test",
            is_main=True,
            user_id=user_id,
            **default_filter_data
        )
        setting_db.get_primary_setting.return_value = setting

        await user_service.push_primary_setting({"sub": str(user_id)})

        setting_db.get_primary_setting.assert_called_once_with(user_id)
        redis_client.save_setting.assert_called_once_with(
            setting=convert_settings_to_model(setting),
            user_id=str(user_id),
            ttl=900
        )

    @pytest.mark.asyncio
    async def test_push_primary_setting_not_exists(self, user_service, setting_db, redis_client):
        setting_db.get_primary_setting.return_value = None

        with pytest.raises(EntityNotExistException):
            await user_service.push_primary_setting({"sub": "1"})
        setting_db.get_primary_setting.assert_called_once_with(1)
        redis_client.save_setting.assert_not_called()

    @pytest.mark.asyncio
    async def test_push_primary_setting_redis_error(self, user_service, setting_db, redis_client, default_filter_data):
        user_id = 1
        setting = Setting(
            id=1,
            name="Test",
            is_main=True,
            user_id=user_id,
            **default_filter_data
        )
        setting_db.get_primary_setting.return_value = setting
        redis_client.save_setting.side_effect = Exception("Redis error")

        with pytest.raises(Exception):
            await user_service.push_primary_setting({"sub": str(user_id)})
        setting_db.get_primary_setting.assert_called_once_with(user_id)
        redis_client.save_setting.assert_called_once_with(
            setting=convert_settings_to_model(setting),
            user_id=str(user_id),
            ttl=900
        )
