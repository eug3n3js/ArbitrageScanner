from fastapi.exceptions import HTTPException


class InvalidTokenException(HTTPException):
    """Exception raised when JWT token is invalid.
    
    Attributes:
        status_code (int): HTTP status code (401)
        detail (str): Error message
    """
    def __init__(self, message: str):
        super().__init__(status_code=401,
                         detail=f"Authentication failed {message}")


class UserAlreadyExistsException(HTTPException):
    """Exception raised when user already exists.
    
    Attributes:
        status_code (int): HTTP status code (400)
        detail (str): Error message
    """
    def __init__(self, message: str):
        super().__init__(status_code=400,
                         detail=message)


class UserDoesNotExistsException(HTTPException):
    """Exception raised when user not found.
    
    Attributes:
        status_code (int): HTTP status code (404)
        detail (str): Error message
    """
    def __init__(self, message: str):
        super().__init__(status_code=400,
                         detail=message)


class InvalidPasswordException(HTTPException):
    """Exception raised when password is incorrect.
    
    Attributes:
        status_code (int): HTTP status code (401)
        detail (str): Error message
    """
    def __init__(self, message: str):
        super().__init__(status_code=400,
                         detail=message)


class EntityNotExistException(HTTPException):
    """Exception raised when entity not found.
    
    Attributes:
        status_code (int): HTTP status code (404)
        detail (str): Error message
    """
    def __init__(self, message: str):
        super().__init__(status_code=400,
                         detail=message)


class IncorrectDataException(HTTPException):
    """Exception raised when data is incorrect.
    
    Attributes:
        status_code (int): HTTP status code (400)
        detail (str): Error message
    """
    def __init__(self, message: str):
        super().__init__(status_code=400,
                         detail=message)


class NotAllowedAccessException(HTTPException):
    """Exception raised when access is not allowed.
    
    Attributes:
        status_code (int): HTTP status code (403)
        detail (str): Error message
    """
    def __init__(self, message: str):
        super().__init__(status_code=403,
                         detail=message)


class EntityUnprocessableException(HTTPException):
    """Exception raised when entity is unprocessable.
    
    Attributes:
        status_code (int): HTTP status code (422)
        detail (str): Error message
    """
    def __init__(self, message: str):
        super().__init__(status_code=422,
                         detail=message)


class RateLimitException(HTTPException):
    """Exception raised when rate limit is exceeded.
    
    Attributes:
        status_code (int): HTTP status code (429)
        detail (str): Error message
    """
    def __init__(self, message: str):
        super().__init__(status_code=429,
                         detail="Too many request for endpoint: " + message)


class ServiceUnavailableException(HTTPException):
    """Exception raised when service is unavailable.
    
    Attributes:
        status_code (int): HTTP status code (503)
        detail (str): Error message
    """
    def __init__(self, message: str = "This service are currently unavailable"):
        super().__init__(status_code=500,
                         detail=message)
