import asyncio
import logging
import time
from typing import AsyncIterator

from app.config import get_settings
from app.services.event_publisher import publish_inference_event
from app.services.llm_provider import LlmProvider
from app.services.openai_provider import OpenAiProvider
from app.services.openrouter_provider import OpenRouterProvider

logger = logging.getLogger(__name__)

PROVIDERS = {
    "openrouter": OpenRouterProvider(),
    "openai": OpenAiProvider(),
}

settings = get_settings()


class LlmClient:
    """SDK wrapper around LLM providers that captures inference metadata."""
    
    def __init__(self, provider: LlmProvider):
        self.provider = provider
    
    async def generate(
        self,
        messages: list[dict],
        model: str,
        api_key: str,
        base_url: str | None = None,
        conversation_id: str | None = None,
        **kwargs,
    ) -> AsyncIterator[tuple[str, dict]]:
        """
        Yields (token, metadata) tuples.
        After the stream completes, metadata contains full inference data.
        """
        start_time = time.time()
        tokens = []
        status = "success"
        error_message = None
        
        try:
            async for token in self.provider.generate(
                messages=messages,
                model=model,
                api_key=api_key,
                base_url=base_url,
                stream=True,
                **kwargs,
            ):
                tokens.append(token)
                yield token, {}
        except asyncio.CancelledError:
            status = "cancelled"
            logger.info(f"Generation cancelled for conversation {conversation_id}")
            raise
        except Exception as e:
            status = "error"
            error_message = str(e)
            logger.error(f"Generation error for conversation {conversation_id}: {e}")
        finally:
            end_time = time.time()
            latency_ms = int((end_time - start_time) * 1000)
            
            full_response = "".join(tokens)
            
            # We don't have exact token counts from streaming; estimate or leave for non-stream
            # In a real implementation, we'd make a follow-up call or use provider-specific headers
            tokens_input = len(str(messages)) // 4  # Very rough estimate
            tokens_output = len(full_response) // 4  # Very rough estimate
            
            metadata = {
                "provider": self.provider.name,
                "model": model,
                "latency_ms": latency_ms,
                "tokens_input": tokens_input,
                "tokens_output": tokens_output,
                "status": status,
                "error_message": error_message,
                "request_preview": str(messages[-1].get("content", ""))[:200] if messages else None,
                "response_preview": full_response[:500],
                "conversation_id": conversation_id,
                "timestamp_start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(start_time)),
                "timestamp_end": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(end_time)),
            }
            
            # Publish to event bus (async, non-blocking)
            asyncio.create_task(publish_inference_event(metadata))
            
            # Yield final metadata
            yield "", metadata
    
    async def validate(self, api_key: str, base_url: str | None = None) -> bool:
        """Validate the provider's API key and base URL."""
        return await self.provider.validate_key(api_key, base_url)


def get_provider(name: str) -> LlmProvider:
    """Return a registered provider instance by name."""
    provider = PROVIDERS.get(name)
    if not provider:
        raise ValueError(f"Unknown provider: {name}. Available: {list(PROVIDERS.keys())}")
    return provider
