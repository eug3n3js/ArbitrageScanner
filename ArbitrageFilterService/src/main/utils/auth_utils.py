from ..exceptions import InvalidTokenException
from ..utils.jwt_utils import decode_jwt


def get_payload_access_token(bearer: str) -> dict:
    """
    Extracts and validates the payload from a JWT access token.
    
    Args:
        bearer (str): JWT token string
        
    Returns:
        dict: Decoded token payload
        
    Raises:
        InvalidTokenException: If token is invalid or expired
    """
    if len(bearer) < 8 or bearer[:7] != "Bearer ":
        raise InvalidTokenException("Invalid token structure")
    token = bearer[7:]
    payload = decode_jwt(token=token)
    current_token_type = payload.get("type")
    if current_token_type != "access":
        raise InvalidTokenException("Invalid token type")
    if not payload.get("sub") or not payload.get("exp"):
        raise InvalidTokenException("Invalid token structure")
    return payload
