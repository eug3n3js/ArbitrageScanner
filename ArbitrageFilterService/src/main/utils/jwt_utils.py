from jwt import InvalidTokenError, decode
from pathlib import Path

from ..domain.config import Config
from ..exceptions import InvalidTokenException

config = Config.from_yaml()

BASE_DIR = Path(__file__).parent.parent.parent.parent


def decode_jwt(token: str | bytes):
    """
    Decodes and validates a JWT token using the configured public key.
    
    Args:
        token (str | bytes): JWT token to decode
        
    Returns:
        dict: Decoded token payload
        
    Raises:
        InvalidTokenException: If token is invalid or expired
        
    Note:
        Uses the public key and algorithm specified in the application config
    """
    full_path: Path = BASE_DIR / config.jwt.public_key_path
    key = full_path.read_text()
    algorithm = config.jwt.algorithm
    try:
        return decode(jwt=token,
                      key=key,
                      algorithms=[algorithm])
    except InvalidTokenError:
        raise InvalidTokenException("Invalid or expired token")
