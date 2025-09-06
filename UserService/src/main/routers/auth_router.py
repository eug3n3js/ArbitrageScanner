from fastapi import APIRouter, Depends

from ..dto import UserLogin
from ..services.auth_service import AuthService
from ..utils.auth_utils import get_payload_refresh_token

router = APIRouter(prefix="/auth")


@router.post("/login")
async def login(user: UserLogin,
                auth_service: AuthService = Depends(AuthService.get_instance)):
    """Login endpoint.
    
    Authenticates user and returns access and refresh tokens.
    
    Args:
        user (UserLogin): User credentials
        auth_service (AuthService): Auth service instance
        
    Returns:
        TokenInfo: Generated access and refresh tokens
        
    Raises:
        UserDoesNotExistsException: If user not found
        InvalidPasswordException: If password is incorrect
    """
    return await auth_service.login(user)


@router.post("/register")
async def register(user: UserLogin,
                   auth_service: AuthService = Depends(AuthService.get_instance)):
    """Register endpoint.
    
    Registers new user and returns access and refresh tokens.
    
    Args:
        user (UserLogin): User credentials
        auth_service (AuthService): Auth service instance
        
    Returns:
        TokenInfo: Generated access and refresh tokens
        
    Raises:
        UserAlreadyExistsException: If user already exists
    """
    return await auth_service.register(user)


@router.get("/refreshAccess")
async def refresh_access_token(payload: dict = Depends(get_payload_refresh_token),
                               auth_service: AuthService = Depends(AuthService.get_instance)):
    """Refresh access token endpoint.
    
    Generates new access token using refresh token.
    
    Args:
        payload (dict): Refresh token payload
        auth_service (AuthService): Auth service instance
        
    Returns:
        TokenInfo: New access token
        
    Raises:
        InvalidTokenException: If refresh token is invalid
    """
    return await auth_service.refresh(payload)


@router.delete("/logout")
async def logout(payload: dict = Depends(get_payload_refresh_token),
                 auth_service: AuthService = Depends(AuthService.get_instance)):
    """Logout endpoint.
    
    Invalidates user's refresh token.
    
    Args:
        payload (dict): Refresh token payload
        auth_service (AuthService): Auth service instance
        
    Raises:
        InvalidTokenException: If refresh token is invalid
    """
    await auth_service.logout(payload)
