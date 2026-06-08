from contextlib import asynccontextmanager

import redis.asyncio as aioredis
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.core.logging_config import setup_logging
from app.database import engine
from app.models import Base

settings = get_settings()

redis_client: aioredis.Redis | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan, including database and Redis setup."""
    setup_logging(settings.log_level)
    
    # Create tables (for dev; in production use Alembic)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Connect to Redis
    global redis_client
    redis_client = aioredis.from_url(
        settings.redis_url,
        decode_responses=True,
    )
    
    yield
    
    # Shutdown
    await redis_client.close()
    await engine.dispose()


app = FastAPI(
    title="Ollive Inference Logger",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import and include routers after app creation to avoid circular imports
from app.api import chat, conversations, dashboard, health, ingestion, settings as settings_api

app.include_router(chat.router, prefix="/api")
app.include_router(conversations.router, prefix="/api")
app.include_router(settings_api.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(ingestion.router, prefix="/api")
app.include_router(health.router, prefix="/api")
