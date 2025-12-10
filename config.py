"""Configuration management for environment variables."""

import os
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # OpenAI Configuration
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_max_tokens: int = 1000
    openai_temperature: float = 0.7

    # API Configuration
    api_title: str = "AI Service API"
    api_version: str = "0.1.0"
    api_description: str = "FastAPI backend for AI services with OpenAI integration"

    # Server Configuration
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    def __init__(self, **kwargs):
        """Initialize settings with environment variable support."""
        # Support OPEN_AI_KEY as alternative to openai_api_key
        if "openai_api_key" not in kwargs:
            openai_key = os.getenv("OPEN_AI_KEY") or os.getenv("OPENAI_API_KEY")
            if openai_key:
                kwargs["openai_api_key"] = openai_key

        super().__init__(**kwargs)


# Global settings instance
settings = Settings()

