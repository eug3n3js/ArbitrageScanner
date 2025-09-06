from fastapi import FastAPI, status
from fastapi.responses import ORJSONResponse
from pydantic import ValidationError
from starlette.requests import Request

from .exceptions import IncorrectInputError, ServiceUnavailableError, DataValidationError, BadRequestError


def register_error_handlers(app: FastAPI):
    """
    Register error handlers for the FastAPI application.
    
    Args:
        app (FastAPI): FastAPI application instance
        
    Note:
        This function registers handlers for the following exceptions:
        - BadRequestError: Returns 400 Bad Request
        - ValidationError: Returns 422 Unprocessable Entity
        - IncorrectInputError: Returns 422 Unprocessable Entity
        - ServiceUnavailableError: Returns 503 Service Unavailable
        - DataValidationError: Returns 500 Internal Server Error
    """

    @app.exception_handler(BadRequestError)
    def handle_incorrect_input_validation_error(req: Request, exc: BadRequestError):
        """
        Handle BadRequestError exceptions.
        
        Args:
            req (Request): FastAPI request object
            exc (BadRequestError): The exception that was raised
            
        Returns:
            ORJSONResponse: JSON response with 400 status code
        """
        return ORJSONResponse(status_code=status.HTTP_400_BAD_REQUEST,
                              content={
                                  'message': exc.message
                              })

    @app.exception_handler(ValidationError)
    def handle_pydantic_validation_error(req: Request, exc: ValidationError):
        """
        Handle Pydantic ValidationError exceptions.
        
        Args:
            req (Request): FastAPI request object
            exc (ValidationError): The exception that was raised
            
        Returns:
            ORJSONResponse: JSON response with 422 status code
        """
        return ORJSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                              content={
                                  'message': exc.errors()
                              })

    @app.exception_handler(IncorrectInputError)
    def handle_incorrect_input_validation_error(req: Request, exc: IncorrectInputError):
        """
        Handle IncorrectInputError exceptions.
        
        Args:
            req (Request): FastAPI request object
            exc (IncorrectInputError): The exception that was raised
            
        Returns:
            ORJSONResponse: JSON response with 422 status code
        """
        return ORJSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                              content={
                                  'message': exc.message
                              })

    @app.exception_handler(ServiceUnavailableError)
    def handle_service_unavailable_error(req: Request, exc: ServiceUnavailableError):
        """
        Handle ServiceUnavailableError exceptions.
        
        Args:
            req (Request): FastAPI request object
            exc (ServiceUnavailableError): The exception that was raised
            
        Returns:
            ORJSONResponse: JSON response with 503 status code
        """
        return ORJSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                              content={
                                  'message': exc.message
                              })

    @app.exception_handler(DataValidationError)
    def handle_service_unavailable_error(req: Request, exc: DataValidationError):
        """
        Handle DataValidationError exceptions.
        
        Args:
            req (Request): FastAPI request object
            exc (DataValidationError): The exception that was raised
            
        Returns:
            ORJSONResponse: JSON response with 500 status code
        """
        return ORJSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                              content={
                                  'message': exc.message
                              })
