class InvalidTokenException(Exception):
    """
    Exception raised when JWT token validation fails.
    
    This exception is raised in the following cases:
    - Token is malformed
    - Token has expired
    - Token signature is invalid
    - Token algorithm is not supported
    
    Attributes:
        message (str): Detailed error message explaining the validation failure
    """
    def __init__(self, message: str):
        super().__init__(f"Authentication failed {message}")


class UserAlreadyRegisteredException(Exception):
    """
    Exception raised when attempting to register a user that is already registered.
    
    This exception is raised when:
    - A user tries to establish a new WebSocket connection while having an active session
    - A user's session is still active in the system
    
    Note:
        This is a security measure to prevent multiple active sessions for the same user
    """
    def __init__(self):
        super().__init__(f"User already registered")
