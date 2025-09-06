import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pytest
from unittest.mock import AsyncMock
import bcrypt
import time
from pydantic import BaseModel

from src.main.services.auth_service import AuthService
from src.main.dto.user import UserLogin
from src.main.dto.token import TokenInfo
from src.main.exceptions import UserDoesNotExistsException, InvalidPasswordException, InvalidTokenException, UserAlreadyExistsException
from src.main.domain.user import User
from src.main.utils.jwt_utils import decode_jwt
from src.main.utils.auth_utils import validate_token


class TestAuthService:
    @pytest.fixture(autouse=True)
    def reset_singleton(self):
        AuthService._instance = None
        yield

    @pytest.fixture
    def user_db(self):
        return AsyncMock()

    @pytest.fixture
    def redis_client(self):
        return AsyncMock()

    @pytest.fixture
    def auth_service(self, user_db, redis_client):
        AuthService.initialize(
            user_db=user_db,
            redis_client=redis_client,
            expire_access=15,
            expire_refresh=48
        )
        return AuthService.get_instance()

    @pytest.mark.asyncio
    async def test_login_success(self, auth_service, user_db, redis_client):
        user_id = 1
        username = "test"
        password = "password123"
        hashed_password = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
        user = User(id=user_id, username=username, hashed_password=hashed_password)
        
        user_db.get_user_by_username.return_value = user
        redis_client.save_refresh.return_value = None

        result = await auth_service.login(UserLogin(username=username, password=password))

        assert isinstance(result, BaseModel)
        assert isinstance(result, TokenInfo)
        assert result.token_type == "Bearer"
        
        access_payload = decode_jwt(result.access_token)
        assert access_payload["sub"] == str(user_id)
        assert access_payload["type"] == "access"
        assert access_payload["exp"] > int(time.time())
        validate_token(access_payload, "access")
        
        refresh_payload = decode_jwt(result.refresh_token)
        assert refresh_payload["sub"] == str(user_id)
        assert refresh_payload["type"] == "refresh"
        assert refresh_payload["exp"] > int(time.time())
        assert "jti" in refresh_payload
        validate_token(refresh_payload, "refresh")
        
        user_db.get_user_by_username.assert_called_once_with(username)
        redis_client.save_refresh.assert_called_once()


    @pytest.mark.asyncio
    async def test_login_user_not_exists(self, auth_service, user_db):
        user_db.get_user_by_username.return_value = None
        
        with pytest.raises(UserDoesNotExistsException):
            await auth_service.login(UserLogin(username="test", password="password123"))

    @pytest.mark.asyncio
    async def test_logout_success(self, auth_service, redis_client):
        payload = {"sub": "1", "jti": "test_uuid"}
        redis_client.get_refresh_by_id.return_value = "test_uuid"
        
        await auth_service.logout(payload)
        
        redis_client.get_refresh_by_id.assert_called_once_with("1")
        redis_client.delete_refresh.assert_called_once_with(1)

    @pytest.mark.asyncio
    async def test_logout_invalid_token(self, auth_service, redis_client):
        payload = {"sub": "1", "jti": "test_uuid"}
        redis_client.get_refresh_by_id.return_value = "different_uuid"

        with pytest.raises(InvalidTokenException):
            await auth_service.logout(payload)

    @pytest.mark.asyncio
    async def test_register_success(self, auth_service, user_db, redis_client):
        username = "new"
        password = "password123"
        user_id = 1
        new_user = User(id=user_id, username=username, hashed_password=bcrypt.hashpw(password.encode(), bcrypt.gensalt()))
        
        user_db.create_user.return_value = new_user
        redis_client.save_refresh.return_value = None

        result = await auth_service.register(UserLogin(username=username, password=password))

        assert isinstance(result, BaseModel)
        assert isinstance(result, TokenInfo)
        assert result.token_type == "Bearer"
        
        access_payload = decode_jwt(result.access_token)
        assert access_payload["sub"] == str(user_id)
        assert access_payload["type"] == "access"
        assert access_payload["exp"] > int(time.time())
        validate_token(access_payload, "access")
        
        refresh_payload = decode_jwt(result.refresh_token)
        assert refresh_payload["sub"] == str(user_id)
        assert refresh_payload["type"] == "refresh"
        assert refresh_payload["exp"] > int(time.time())
        assert "jti" in refresh_payload
        validate_token(refresh_payload, "refresh")
        
        user_db.create_user.assert_called_once()
        redis_client.save_refresh.assert_called_once()


    @pytest.mark.asyncio
    async def test_register_user_already_exists(self, auth_service, user_db):
        username = "existing"
        password = "password123"
        user_db.create_user.side_effect = UserAlreadyExistsException("User already exists")
        
        with pytest.raises(UserAlreadyExistsException):
            await auth_service.register(UserLogin(username=username, password=password))

    @pytest.mark.asyncio
    async def test_refresh_success(self, auth_service, redis_client):
        user_id = "1"
        uuid = "test_uuid"
        payload = {
            "sub": user_id,
            "jti": uuid,
            "type": "refresh"
        }
        redis_client.get_refresh_by_id.return_value = uuid
        
        result = await auth_service.refresh(payload)
        
        assert isinstance(result, BaseModel)
        assert isinstance(result, TokenInfo)
        assert result.token_type == "Bearer"
        assert result.refresh_token is None
        
        access_payload = decode_jwt(result.access_token)
        assert access_payload["sub"] == user_id
        assert access_payload["type"] == "access"
        assert access_payload["exp"] > int(time.time())
        validate_token(access_payload, "access")
        redis_client.get_refresh_by_id.assert_called_once_with(user_id)

    @pytest.mark.asyncio
    async def test_refresh_invalid_token(self, auth_service, redis_client):
        user_id = "1"
        uuid = "test_uuid"
        payload = {
            "sub": user_id,
            "jti": uuid,
            "type": "refresh"
        }
        redis_client.get_refresh_by_id.return_value = "different_uuid"
        
        with pytest.raises(InvalidTokenException):
            await auth_service.refresh(payload)

    @pytest.mark.asyncio
    async def test_refresh_token_not_found(self, auth_service, redis_client):
        user_id = "1"
        uuid = "test_uuid"
        payload = {
            "sub": user_id,
            "jti": uuid,
            "type": "refresh"
        }
        redis_client.get_refresh_by_id.return_value = None
        
        with pytest.raises(InvalidTokenException):
            await auth_service.refresh(payload)

    @pytest.mark.asyncio
    async def test_login_invalid_password(self, auth_service, user_db):
        user_id = 1
        username = "test"
        correct_password = "correct_password"
        wrong_password = "wrong_password"
        hashed_password = bcrypt.hashpw(correct_password.encode(), bcrypt.gensalt())
        user = User(id=user_id, username=username, hashed_password=hashed_password)
        
        user_db.get_user_by_username.return_value = user

        with pytest.raises(InvalidPasswordException):
            await auth_service.login(UserLogin(username=username, password=wrong_password))

        user_db.get_user_by_username.assert_called_once_with(username)