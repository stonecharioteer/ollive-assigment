from abc import ABC, abstractmethod
from typing import AsyncIterator


class LlmProvider(ABC):
    """Abstract base class for LLM provider integrations."""

    @abstractmethod
    async def generate(
        self,
        messages: list[dict],
        model: str,
        api_key: str,
        base_url: str | None = None,
        stream: bool = True,
        **kwargs,
    ) -> AsyncIterator[str]:
        """Yield tokens or full response chunks."""
        ...
    
    @abstractmethod
    async def validate_key(self, api_key: str, base_url: str | None = None) -> bool:
        """Test if the configured API key works."""
        ...
    
    @abstractmethod
    def extract_usage(self, response_data: dict) -> dict:
        """Extract token usage from response. Returns {"input": int, "output": int}."""
        ...
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the provider's unique name."""
        ...
    
    @property
    @abstractmethod
    def default_base_url(self) -> str:
        """Return the provider's default API base URL."""
        ...
