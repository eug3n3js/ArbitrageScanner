class RateLimitExceededError(Exception):
    """
    Exception raised when a rate limit is exceeded.
    
    Attributes:
        message (str): Error message describing the rate limit violation
    """
    def __init__(self, message: str = "Rate limit exceeded"):
        self.message = message
        super().__init__(self.message)


class ResponseError(Exception):
    """
    Exception raised when there is an error in the response from a service.
    
    Attributes:
        message (str): Error message describing the response error
    """
    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)


class BadRequestError(Exception):
    """
    Exception raised when a request is malformed or invalid.
    
    Attributes:
        message (str): Error message describing the bad request
    """
    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)


class ConfigurationError(Exception):
    """
    Exception raised when there is an error in the application configuration.
    
    Attributes:
        message (str): Error message describing the configuration error
    """
    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)


class DataValidationError(Exception):
    """
    Exception raised when data validation fails.
    
    Attributes:
        message (str): Error message describing the validation failure
    """
    def __init__(self, message: str = "Failed response validation from third-party service"):
        self.message = message
        super().__init__(self.message)


class ServiceUnavailableError(Exception):
    """
    Exception raised when a third-party service is unavailable.
    
    Attributes:
        message (str): Error message indicating service unavailability
    """
    def __init__(self, message: str = "Third-party service is currently unavailable"):
        self.message = message
        super().__init__(self.message)


class IncorrectInputError(Exception):
    """
    Exception raised when user input is incorrect or invalid.
    
    Attributes:
        message (str): Error message describing the incorrect input
    """
    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)
