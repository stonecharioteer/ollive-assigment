import logging

from cryptography.fernet import Fernet
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import ProviderSetting
from app.schemas import (
    ProviderConfig,
    ProviderConfigResponse,
    SettingsResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter()
settings = get_settings()

# Simple Fernet encryption for demo purposes
_fernet = Fernet(settings.encryption_key.ljust(32)[:32].encode())


def _encrypt(text: str) -> str:
    return _fernet.encrypt(text.encode()).decode()


def _decrypt(text: str) -> str:
    return _fernet.decrypt(text.encode()).decode()


@router.get("/settings", response_model=SettingsResponse)
async def get_settings(db: AsyncSession = Depends(get_db)):
    """Return all provider settings and the active provider."""
    result = await db.execute(select(ProviderSetting))
    providers = result.scalars().all()
    
    active_provider = None
    for p in providers:
        if p.is_active:
            active_provider = p.provider
            break
    
    return SettingsResponse(
        providers=[
            ProviderConfigResponse.model_validate(p)
            for p in providers
        ],
        active_provider=active_provider,
    )


@router.post(
    "/settings",
    response_model=ProviderConfigResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_or_update_settings(
    config: ProviderConfig,
    db: AsyncSession = Depends(get_db),
):
    """Create or update a provider configuration and API key."""
    # Check if provider already exists
    result = await db.execute(
        select(ProviderSetting).where(ProviderSetting.provider == config.provider)
    )
    existing = result.scalar_one_or_none()
    
    if existing:
        existing.api_key_encrypted = _encrypt(config.api_key)
        existing.base_url = config.base_url
        existing.default_model = config.default_model
        existing.is_active = config.is_active
        
        # If activating this provider, deactivate others
        if config.is_active:
            other_providers = await db.execute(
                select(ProviderSetting)
                .where(ProviderSetting.provider != config.provider)
            )
            for other in other_providers.scalars().all():
                other.is_active = False
    else:
        new_setting = ProviderSetting(
            provider=config.provider,
            api_key_encrypted=_encrypt(config.api_key),
            base_url=config.base_url,
            default_model=config.default_model,
            is_active=config.is_active,
        )
        db.add(new_setting)
    
    await db.commit()
    
    # Return refreshed
    result = await db.execute(
        select(ProviderSetting).where(ProviderSetting.provider == config.provider)
    )
    provider = result.scalar_one()
    
    return ProviderConfigResponse.model_validate(provider)


@router.delete("/settings/{provider}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_provider(provider: str, db: AsyncSession = Depends(get_db)):
    """Remove a provider configuration."""
    result = await db.execute(
        select(ProviderSetting).where(ProviderSetting.provider == provider)
    )
    setting = result.scalar_one_or_none()
    
    if not setting:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Provider {provider} not found",
        )
    
    await db.delete(setting)
    await db.commit()
    
    return None
