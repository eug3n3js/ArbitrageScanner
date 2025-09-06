"""
Main application entry point for the Exchange Collection Service.
This module initializes the FastAPI application and configures all necessary components.
"""

from fastapi import FastAPI

from .routers.data_manager_router import router as data_manager_router
from .exceptions import register_error_handlers
from .utils.start_helper import lifespan, run_app, configure_logging


app = FastAPI(lifespan=lifespan)
app.include_router(data_manager_router)
register_error_handlers(app)
configure_logging()

if __name__ == '__main__':
    run_app(app_name='app')
