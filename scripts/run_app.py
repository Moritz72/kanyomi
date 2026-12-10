from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import create_engine

from kanyomi.app.configuration import AppConfiguration
from kanyomi.app.router import router


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Lifespan for the app."""
    engine = create_engine("sqlite:///kanyomi.db")

    app.state.configuration = AppConfiguration(database_engine=engine)

    yield


app = FastAPI(title="KanYomi", lifespan=_lifespan)
app.include_router(router)
