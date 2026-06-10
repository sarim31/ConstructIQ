"""Pluggable AI provider.

The app must run with zero API keys (mock) and upgrade to real Claude by
setting ANTHROPIC_API_KEY — no code changes. Everything downstream depends
only on this interface.
"""
from abc import ABC, abstractmethod
from functools import lru_cache


class AIProvider(ABC):
    name: str

    @abstractmethod
    def answer(self, question: str, context_chunks: list[str]) -> str:
        """Answer a plain-English question grounded in the given document chunks."""


@lru_cache
def get_ai_provider() -> AIProvider:
    from app.config import get_settings

    settings = get_settings()
    if settings.ai_provider_name == "claude":
        from app.services.ai.claude_provider import ClaudeProvider

        return ClaudeProvider(api_key=settings.anthropic_api_key)
    from app.services.ai.mock_provider import MockProvider

    return MockProvider()
