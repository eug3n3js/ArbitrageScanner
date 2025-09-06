from pydantic import BaseModel


class TokenInfo(BaseModel):
    """Token info.
    
    This class defines the token info.
    
    Attributes:
        access_token (str): The access token
        refresh_token (str): The refresh token
        token_type (str): The token type
    """
    access_token: str = None
    refresh_token: str = None
    token_type: str = "Bearer"
