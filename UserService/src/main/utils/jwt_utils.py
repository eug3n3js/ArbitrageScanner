from pathlib import Path

import jwt
from jwt import InvalidTokenError

from ..domain import Config
from ..exceptions import InvalidTokenException

config = Config.from_yaml()

BASE_DIR = Path(__file__).parent.parent.parent.parent


def encode_jwt(payload: dict):
    """Encodes JWT token with given payload.
    
    Args:
        payload (dict): Data to encode in token
        
    Returns:
        str: Encoded JWT token
        
    Raises:
        FileNotFoundError: If private key file not found
        jwt.PyJWTError: If token encoding fails
    """
    full_path: Path = BASE_DIR / config.jwt.private_key_path
    key = full_path.read_text()
    algorithm = config.jwt.algorithm
    return jwt.encode(payload=payload,
                      key=key,
                      algorithm=algorithm)


def decode_jwt(token: str | bytes):
    """Decodes and validates JWT token.
    
    Args:
        token (str | bytes): JWT token to decode
        
    Returns:
        dict: Decoded token payload
        
    Raises:
        InvalidTokenException: If token is invalid or expired
        FileNotFoundError: If public key file not found
    """
    full_path: Path = BASE_DIR / config.jwt.public_key_path
    key = full_path.read_text()
    algorithm = config.jwt.algorithm
    try:
        return jwt.decode(jwt=token,
                          key=key,
                          algorithms=[algorithm])
    except InvalidTokenError:
        raise InvalidTokenException("Invalid token or expired token")
