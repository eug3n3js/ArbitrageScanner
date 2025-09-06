from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from ..exceptions import InvalidTokenException
from ..utils.jwt_utils import decode_jwt

oauth2 = OAuth2PasswordBearer(tokenUrl="/login")


def get_current_token_payload(token: str = Depends(oauth2)) -> dict:
    """Gets and validates current token payload.
    
    Args:
        token (str): JWT token from OAuth2 dependency
        
    Returns:
        dict: Decoded token payload
        
    Raises:
        InvalidTokenException: If token is invalid
    """
    payload = decode_jwt(token=token)
    return payload


def validate_token(payload: dict,
                   token_type: str):
    """Gets and validates current token payload.
    
    Args:
        token (str): JWT token from OAuth2 dependency
        
    Returns:
        dict: Decoded token payload
        
    Raises:
        InvalidTokenException: If token is invalid
    """
    current_token_type = payload.get("type")
    if current_token_type != token_type:
        raise InvalidTokenException("Invalid token type")
    if token_type == "refresh" and not payload.get("jti"):
        raise InvalidTokenException("Invalid token structure")
    if not payload.get("sub") or not payload.get("exp"):
        raise InvalidTokenException("Invalid token structure")


def get_payload_access_token(payload: dict = Depends(get_current_token_payload)) -> dict:
    """Validates and returns access token payload.
    
    Args:
        payload (dict): Token payload from dependency
        
    Returns:
        dict: Validated access token payload
        
    Raises:
        InvalidTokenException: If token is not an access token
    """
    validate_token(payload=payload, token_type="access")
    return payload


def get_payload_refresh_token(payload: dict = Depends(get_current_token_payload)) -> dict:
    """Validates and returns refresh token payload.
    
    Args:
        payload (dict): Token payload from dependency
        
    Returns:
        dict: Validated refresh token payload
        
    Raises:
        InvalidTokenException: If token is not a refresh token
    """
    validate_token(payload=payload, token_type="refresh")
    return payload
