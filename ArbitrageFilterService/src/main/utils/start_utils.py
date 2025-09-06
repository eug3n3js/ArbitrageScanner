import asyncio
import uvicorn
from contextlib import asynccontextmanager

from .build_dependency import build_dependency
from ..domain.config import Config
from ..user_service import UserService


@asynccontextmanager
async def lifespan(app):
    """
    FastAPI lifespan context manager for application startup and shutdown.
    
    Args:
        app: FastAPI application instance
        
    Yields:
        None
        
    Note:
        - Initializes all dependencies on startup
        - Starts arbitrage sending task
        - Cancels the task on shutdown
    """
    await build_dependency()
    task = asyncio.create_task(UserService.get_instance().perform_arbitrage_sending())
    yield
    task.cancel()


def run_app(app_name: str):
    """
    Runs the FastAPI application with the specified configuration.
    
    Args:
        app_name (str): Name of the application to run
        
    Note:
        The application is run with hot-reload enabled and configured
        according to settings in config.yml
    """
    conf = Config.from_yaml()
    uvicorn.run(f"src.main.main:{app_name}",
                host=conf.app.host,
                port=conf.app.port,
                workers=conf.app.workers,
                reload=True)
