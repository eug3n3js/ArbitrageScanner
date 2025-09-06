from pydantic import BaseModel


class UserLogin(BaseModel):
    """User login.
    
    This class defines the user login.
    
    Attributes:
        username (str): The username
        password (str): The password
    """
    username: str
    password: str   


class UserRegister(BaseModel):
    """User register.
    
    This class defines the user register.
    
    Attributes:
        username (str): The username
        hashed_password (bytes): The hashed password
    """
    username: str
    hashed_password: bytes
