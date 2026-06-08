import json
import logging
from typing import AsyncIterator

import httpx

from app.services.llm_provider import LlmProvider

logger = logging.getLogger(__name__)


class OpenRouterProvider(LlmProvider):
    """Concrete LLM provider for the OpenRouter API."""

    @property
    def name(self) -> str:
        """Return the provider's unique name."""
        return "openrouter"
    
    @property
    def default_base_url(self) -> str:
        """Return the provider's default API base URL."""
        return "https://openrouter.ai/api/v1"
    
    async def generate(
        self,
        messages: list[dict],
        model: str,
        api_key: str,
        base_url: str | None = None,
        stream: bool = True,
        **kwargs,
    ) -> AsyncIterator[str]:
        """Stream chat completion tokens from OpenRouter."""
        url = f"{(base_url or self.default_base_url).rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://ollive.ai",
            "X-Title": "Ollive Inference Logger",
        }
        
        payload = {
            "model": model,
            "messages": messages,
            "stream": stream,
            **kwargs,
        }
        
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                url,
                headers=headers,
                json=payload,
            ) as response:
                response.raise_for_status()
                
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        
                        try:
                            event = json.loads(data)
                            choices = event.get("choices", [])
                            if choices:
                                delta = choices[0].get("delta", {})
                                content = delta.get("content")
                                if content:
                                    yield content
                        except json.JSONDecodeError:
                            logger.warning(f"Failed to parse SSE event: {data}")
    
    async def validate_key(self, api_key: str, base_url: str | None = None) -> bool:
        """Validate the OpenRouter API key by listing models."""
        url = f"{(base_url or self.default_base_url).rstrip('/')}/models"
        headers = {
            "Authorization": f"Bearer {api_key}",
        }
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, headers=headers)
                return response.status_code == 200
        except Exception as e:
            logger.warning(f"OpenRouter key validation failed: {e}")
            return False
    
    def extract_usage(self, response_data: dict) -> dict:
        """Extract token usage from an OpenRouter response payload."""
        usage = response_data.get("usage", {})
        return {
            "input": usage.get("prompt_tokens", 0),
            "output": usage.get("completion_tokens", 0),
        }
