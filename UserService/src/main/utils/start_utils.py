from contextlib import asynccontextmanager

import uvicorn

from ..domain import Config
from ..utils.dependency_builder import build_dependency


@asynccontextmanager
async def lifespan(app):
    await build_dependency()
    yield


def run_app(app_name: str):
    conf = Config.from_yaml()
    uvicorn.run(f"src.main.main:{app_name}",
                host=conf.app.host,
                port=conf.app.port,
                workers=conf.app.workers,
                reload=True)
