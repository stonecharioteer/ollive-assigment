"""Tests for core API endpoints that power the settings and health features."""

import pytest
from httpx import AsyncClient

from app.main import app


@pytest.fixture
async def client():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.mark.anyio
async def test_health_check(client: AsyncClient):
    """The app should report itself as healthy so the infrastructure knows it is ready to serve traffic."""
    response = await client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data


@pytest.mark.anyio
async def test_get_settings_empty(client: AsyncClient):
    """When no LLM provider has been configured yet, the settings page should show an empty list so the user knows they need to add one."""
    response = await client.get("/api/settings")
    assert response.status_code == 200
    data = response.json()
    assert data["providers"] == []
    assert data["active_provider"] is None


@pytest.mark.anyio
async def test_create_provider(client: AsyncClient):
    """A user should be able to save their OpenRouter API key and model preference through the settings page."""
    payload = {
        "provider": "openrouter",
        "api_key": "sk-test-key",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "openai/gpt-4o-mini",
        "is_active": True,
    }
    response = await client.post("/api/settings", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["provider"] == "openrouter"
    assert data["is_active"] is True


@pytest.mark.anyio
async def test_delete_provider(client: AsyncClient):
    """A user should be able to remove a provider they no longer want to use."""
    # First create
    payload = {
        "provider": "openai",
        "api_key": "sk-test-key",
        "is_active": False,
    }
    await client.post("/api/settings", json=payload)
    
    # Then delete
    response = await client.delete("/api/settings/openai")
    assert response.status_code == 204
    
    # Verify gone
    response = await client.get("/api/settings")
    data = response.json()
    providers = [p["provider"] for p in data["providers"]]
    assert "openai" not in providers
