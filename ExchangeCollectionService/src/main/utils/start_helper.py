import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI

from ..managers.data_manager import DataManager
from ..utils.config_reader import read_app_config, build_dependencies


def run_app(app_name: str):
    """
    Run the FastAPI application with the specified configuration.
    
    This function:
    1. Reads the application configuration from config.yml
    2. Starts the FastAPI application using uvicorn
    3. Configures the server with the specified host, port, and number of workers
    
    Args:
        app_name (str): Name of the FastAPI application instance
    """
    config = read_app_config("config.yml")
    uvicorn.run(f"src.main.main:{app_name}",
                host=config.host,
                port=config.port,
                workers=config.workers,
                reload=False)


@asynccontextmanager
async def lifespan(fastapi_app: FastAPI):
    """
    Manage the application lifecycle.
    
    This function handles the initialization and cleanup of the application:
    1. Initializes the DataManager with dependencies from config.yml
    2. Starts continuous price collection in the background
    3. Yields control to the application
    4. On shutdown, cancels the price collection task and closes all clients
    
    Args:
        fastapi_app (FastAPI): FastAPI application instance
        
    Yields:
        None: During the application's lifetime
        
    Note:
        This function initializes the DataManager and starts continuous price collection.
        When the application shuts down, it cancels the price collection task and closes all clients.
    """
    manager_config = await build_dependencies("config.yml")
    DataManager.initialize(manager_config)
    task = asyncio.create_task(DataManager.get_instance().continuous_price_collection())
    yield
    task.cancel()
    await DataManager.get_instance().end_clients()


def configure_logging():
    """
    Configure application logging.
    
    This function sets up logging with the following features:
    - Log level: ERROR
    - Log file: log.log in the main directory
    - Format: timestamp - logger name - level - file:line - message
    
    The logging configuration includes:
    1. File handler for persistent logging
    2. Stream handler for console output
    3. Detailed log format with timestamps and source information
    
    """
    current_file = Path(__file__).resolve()
    main_dir = current_file.parent.parent.parent.parent
    logging.basicConfig(level=logging.ERROR,
                        handlers=[
                            logging.FileHandler(main_dir / "log.log", mode="a"),
                            logging.StreamHandler()
                        ],
                        format="%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s")
