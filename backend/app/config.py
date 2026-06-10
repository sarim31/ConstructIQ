"""Application settings.

Reads from environment variables (and a local .env file if present).
Why pydantic-settings: typed, validated config in one place — no scattered
os.environ lookups, and the same Settings object is easy to override in tests.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "ConstructIQ"
    database_url: str = "sqlite:///./constructiq.db"
    anthropic_api_key: str | None = None
    storage_dir: Path = Path("./storage")

    @property
    def ai_provider_name(self) -> str:
        """Mock AI unless a real key is configured — the app must run keyless."""
        return "claude" if self.anthropic_api_key else "mock"


@lru_cache
def get_settings() -> Settings:
    return Settings()
