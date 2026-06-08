"""Shared test fixtures for the backend test suite.

Provides an async HTTP client and an isolated database session for each test.
"""

import pytest
from httpx import AsyncClient

from app.database import AsyncSessionLocal, engine
from app.main import app
from app.models import Base


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="function")
async def db():
    """Gives each test a fresh, empty database so tests do not interfere with one another."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async with AsyncSessionLocal() as session:
        yield session
        await session.rollback()
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client():
    """A configured async HTTP client pointing at the local FastAPI app."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
