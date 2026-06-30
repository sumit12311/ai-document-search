from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=True
    )

    PROJECT_NAME: str = "AI Document Search Platform"
    ENVIRONMENT: Literal["development", "production", "testing"] = "development"
    SECRET_KEY: str = "super_secure_development_only_secret_key"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Relational Database
    DATABASE_URL: str = (
        "postgresql://ai_doc_user:ai_doc_password_secure@localhost:5432/ai_doc_db"
    )

    # Redis Cache & Task Broker
    REDIS_URL: str = "redis://localhost:6379/0"

    # Vector Database
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333

    # Third-Party LLM Provider Keys
    OPENAI_API_KEY: str | None = None
    GEMINI_API_KEY: str | None = None


settings = Settings()
