import os
from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_env: str = "development"
    log_level: str = "info"

    database_url: str = "postgresql+asyncpg://ollive:ollive@db:5432/ollive"
    redis_url: str = "redis://redis:6379/0"

    # For encryption of stored API keys (simple Fernet for demo)
    encryption_key: str = "demo-encryption-key-change-in-production"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
