from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ProviderSetting
from app.config import get_settings

settings = get_settings()


def decrypt_key(encrypted: str) -> str:
    """Decrypt an API key."""
    from cryptography.fernet import Fernet
    _fernet = Fernet(settings.encryption_key.ljust(32)[:32].encode())
    return _fernet.decrypt(encrypted.encode()).decode()


async def get_active_provider_settings(db: AsyncSession) -> ProviderSetting | None:
    """Get the currently active provider settings."""
    result = await db.execute(
        select(ProviderSetting).where(ProviderSetting.is_active == True)
    )
    return result.scalar_one_or_none()


async def get_provider_settings(db: AsyncSession, provider_name: str) -> ProviderSetting | None:
    """Get settings for a specific provider."""
    result = await db.execute(
        select(ProviderSetting).where(ProviderSetting.provider == provider_name)
    )
    return result.scalar_one_or_none()
