"""Orchestrator settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    coupling: Literal["in_process", "http"] = "{{ coupling }}"
    llm_provider: Literal["anthropic", "openai"] = "{{ llm_provider }}"

    anthropic_api_key: str | None = None
    model_id: str = "claude-sonnet-4-6"
    openai_api_key: str | None = None
    openai_model_id: str = "gpt-4o-mini"

    max_parallelism: int = Field(default=4, ge=1, le=64)
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
