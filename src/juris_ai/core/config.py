"""
Application configuration using Pydantic Settings.

Environment variables are loaded from .env file or system environment.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, PostgresDsn, RedisDsn, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with validation."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Juris-AI"
    app_version: str = "0.1.0"
    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    log_level: str = "INFO"

    # API Server
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = ["http://localhost:3000"]

    # Security
    secret_key: SecretStr = Field(default=SecretStr("change-me-in-production"))
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # Database
    database_url: PostgresDsn = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/juris_ai"
    )
    database_pool_size: int = 20
    database_max_overflow: int = 10

    # Redis
    redis_url: RedisDsn = Field(default="redis://localhost:6379/0")
    redis_cache_ttl: int = 3600  # 1 hour

    # Pinecone
    pinecone_api_key: SecretStr = Field(default=SecretStr(""))
    pinecone_environment: str = "us-east-1"
    pinecone_index_name: str = "juris-ai-legal"

    # Cohere (Reranking)
    cohere_api_key: SecretStr = Field(default=SecretStr(""))
    cohere_rerank_model: str = "rerank-english-v3.0"

    # Anthropic (Claude)
    anthropic_api_key: SecretStr = Field(default=SecretStr(""))
    anthropic_model: str = "claude-3-opus-20240229"
    anthropic_max_tokens: int = 4096

    # OpenAI (Embeddings fallback)
    openai_api_key: SecretStr = Field(default=SecretStr(""))

    # LLM Settings
    llm_temperature: float = 0.1
    llm_max_context_tokens: int = 32000
    llm_streaming: bool = True

    # RAG Settings
    rag_chunk_size: int = 1000
    rag_chunk_overlap: int = 200
    rag_top_k: int = 10
    rag_rerank_top_k: int = 5
    rag_hybrid_alpha: float = 0.7  # Weight for dense search (1-alpha for sparse)

    # Citation Validation
    citation_confidence_threshold: float = 0.85
    citation_auto_reject_threshold: float = 0.5

    # AWS Settings
    aws_region: str = "us-east-1"
    aws_access_key_id: SecretStr | None = None
    aws_secret_access_key: SecretStr | None = None
    s3_bucket_documents: str = "juris-ai-documents"
    s3_bucket_processed: str = "juris-ai-processed"

    # Elasticsearch
    elasticsearch_url: str = "http://localhost:9200"
    elasticsearch_index: str = "juris-ai-documents"

    # Celery
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # Rate Limiting
    rate_limit_requests: int = 100
    rate_limit_window: int = 60  # seconds

    # Human-in-the-Loop Thresholds
    compliance_review_keywords: list[str] = Field(
        default=["compliance", "regulatory", "GDPR", "HIPAA", "SEC"]
    )
    high_value_threshold: float = 100000.0  # Dollar amount for human review

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | list[str]) -> list[str]:
        """Parse CORS origins from comma-separated string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment == "production"

    @property
    def database_url_sync(self) -> str:
        """Get synchronous database URL for Alembic migrations."""
        return str(self.database_url).replace("+asyncpg", "")


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()
