"""Tests that the multi-provider adapter layer correctly identifies and normalizes LLM providers."""

from app.services.openai_provider import OpenAiProvider
from app.services.openrouter_provider import OpenRouterProvider


def test_provider_names():
    """Each provider adapter should expose a clear name so the system knows which LLM service is being used."""
    openai = OpenAiProvider()
    openrouter = OpenRouterProvider()
    
    assert openai.name == "openai"
    assert openrouter.name == "openrouter"


def test_default_base_urls():
    """Provider adapters should know their default API endpoints so users do not have to type them manually."""
    openai = OpenAiProvider()
    openrouter = OpenRouterProvider()
    
    assert openai.default_base_url == "https://api.openai.com/v1"
    assert openrouter.default_base_url == "https://openrouter.ai/api/v1"


def test_extract_usage_openai():
    """The OpenAI adapter should extract input and output token counts from the provider response for billing and metrics."""
    provider = OpenAiProvider()
    response = {
        "usage": {
            "prompt_tokens": 10,
            "completion_tokens": 20,
        }
    }
    usage = provider.extract_usage(response)
    assert usage["input"] == 10
    assert usage["output"] == 20


def test_extract_usage_openrouter():
    """The OpenRouter adapter should extract token usage so dashboards can report accurate costs."""
    provider = OpenRouterProvider()
    response = {
        "usage": {
            "prompt_tokens": 5,
            "completion_tokens": 15,
        }
    }
    usage = provider.extract_usage(response)
    assert usage["input"] == 5
    assert usage["output"] == 15


def test_extract_usage_missing():
    """If a provider response omits token usage, the adapter should gracefully default to zero to avoid breaking metrics."""
    provider = OpenAiProvider()
    usage = provider.extract_usage({})
    assert usage["input"] == 0
    assert usage["output"] == 0
