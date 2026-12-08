from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import engine, init_db
from app.routers import recipes


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    await init_db()

    yield

    await engine.dispose()


app = FastAPI(
    title="Recipe Book API",
    description="Асинхронный API кулинарной книги",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Welcome to Recipe Book API!"}


app.include_router(recipes.router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "healthy"}
