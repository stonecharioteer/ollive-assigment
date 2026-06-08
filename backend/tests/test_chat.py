"""Tests for the chat flow: starting conversations, sending messages, and handling missing providers."""

import pytest
from httpx import AsyncClient

from app.main import app


@pytest.fixture
async def client():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.mark.anyio
async def test_chat_without_provider(client: AsyncClient):
    """If a user tries to chat before configuring any LLM provider, the app should reject the request with a clear message directing them to Settings."""
    payload = {"message": "Hello"}
    response = await client.post("/api/chat", json=payload)
    assert response.status_code == 400
    assert "provider" in response.json()["detail"].lower()


@pytest.mark.anyio
async def test_create_conversation(client: AsyncClient):
    """After setting up a provider, a user should be able to send a message and receive a new conversation ID."""
    # Setup provider
    provider_payload = {
        "provider": "openrouter",
        "api_key": "sk-test",
        "default_model": "openai/gpt-4o-mini",
        "is_active": True,
    }
    await client.post("/api/settings", json=provider_payload)
    
    # Create chat
    payload = {"message": "Hello world"}
    response = await client.post("/api/chat", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert "conversation_id" in data
    assert "message_id" in data


@pytest.mark.anyio
async def test_list_conversations_empty(client: AsyncClient):
    """When a user has not started any chats yet, the conversation list should be empty rather than failing."""
    response = await client.get("/api/conversations")
    assert response.status_code == 200
    data = response.json()
    assert data["conversations"] == []
    assert data["total"] == 0
