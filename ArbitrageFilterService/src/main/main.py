from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from .routers import stream_router
from .utils.start_utils import lifespan, run_app



app = FastAPI(lifespan=lifespan)
app.include_router(stream_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


if __name__ == '__main__':
    run_app(app_name='app')
