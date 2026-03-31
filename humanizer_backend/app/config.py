"""Pydantic Settings — all configuration from environment variables."""

from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Core
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    LOG_LEVEL: str = "INFO"
    SECRET_KEY: str = "change-me"

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./humanizer.db"

    # JWT
    JWT_SECRET_KEY: str = "super-secret-jwt-key"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Ollama (primary — free local LLM)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "mistral"

    # Groq (FREE fast inference)
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # Optional paid LLM APIs
    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""

    # Optional paid detector APIs
    GPTZERO_API_KEY: str = ""
    SAPLING_API_KEY: str = ""

    # Pipeline tuning
    MAX_INPUT_CHARS: int = 50000
    SYNC_THRESHOLD_CHARS: int = 1500
    DETECTOR_FEEDBACK_ITERATIONS: int = 3
    DETECTOR_TARGET_SCORE: float = 0.12
    SEMANTIC_SIMILARITY_THRESHOLD: float = 0.82
    LLM_TIMEOUT_SECONDS: int = 60

    # Rate limiting
    RATE_LIMIT_FREE: str = "10/hour"
    RATE_LIMIT_PRO: str = "200/hour"


settings = Settings()
