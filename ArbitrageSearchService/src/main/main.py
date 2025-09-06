import asyncio

from .utils.build_dependency import build_dependency

engine = build_dependency()

asyncio.run(engine.run())
