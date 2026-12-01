"""Create and configure the HealthTrack FastAPI application."""

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.database import close_mongo_connection
from app.routes import router

STATIC_DIRECTORY = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Release the MongoDB client when the application shuts down."""
    yield
    close_mongo_connection()


app = FastAPI(title="HealthTrack", lifespan=lifespan)
app.include_router(router)
app.mount("/", StaticFiles(directory=STATIC_DIRECTORY, html=True), name="static")
