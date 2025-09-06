import asyncio

from fastapi import APIRouter, WebSocket, Depends
from starlette.websockets import WebSocketDisconnect

from ..exceptions import InvalidTokenException, UserAlreadyRegisteredException
from ..user_service.user_service import UserService
from ..utils.auth_utils import get_payload_access_token

router = APIRouter()


@router.websocket("/ws")
async def open_stream(websocket: WebSocket,
                      user_service: UserService = Depends(UserService.get_instance)):
    """
    WebSocket endpoint for establishing and maintaining arbitrage opportunities stream.
    
    This endpoint:
    1. Accepts WebSocket connection
    2. Waits for authentication token (timeout: 60 seconds)
    3. Validates token and creates user session
    4. Maintains connection and handles token updates
    5. Cleans up on disconnection
    
    Args:
        websocket (WebSocket): WebSocket connection instance
        user_service (UserService): UserService instance (injected by FastAPI)
        
    WebSocket Close Codes:
        - 1003: Invalid token
        - 1008: Timeout or user already registered
        
    Note:
        The connection expects:
        - Initial message: JWT token for authentication
        - Subsequent messages: Updated JWT tokens or "ping" for keep-alive
    """
    await websocket.accept()
    try:
        token = await asyncio.wait_for(websocket.receive_text(), 60)
    except asyncio.TimeoutError:
        await websocket.close(code=1008)
        return
    try:
        payload = get_payload_access_token(token)
    except InvalidTokenException:
        await websocket.close(code=1003)
        return
    try:
        await user_service.create_user_session(ws=websocket, payload=payload)
    except UserAlreadyRegisteredException:
        await websocket.close(code=1008)
    try:
        while True:
            token = await websocket.receive_text()
            if token == "ping":
                continue
            await user_service.update_user_session(token)
    except WebSocketDisconnect:
        await user_service.delete_user(int(payload["sub"]))
