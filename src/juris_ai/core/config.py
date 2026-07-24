"""
Application configuration using Pydantic Settings.

Local-first by default: the app runs with NO API keys and makes NO network
calls during analysis. Cloud/research keys are optional and only used by the
(not-yet-built) opt-in, redacted-cloud path.

Environment variables are loaded from `.env` (git-ignored) or the environment.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Shipped placeholder — the app refuses to start outside development with this value.
_DEFAULT_SECRET = "change-me-in-production"


def _default_vault_dir() -> Path:
    """A non-cloud-synced local directory for the matter vault.

    Prefers %LOCALAPPDATA% on Windows (never OneDrive-synced), falling back to
    ~/.juris_ai elsewhere.
    """
    import os

    base = os.environ.get("LOCALAPPDATA")
    root = Path(base) if base else Path.home()
    return root / "juris_ai" / "vault"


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

    # API Server — bind loopback only. This is a private, single-user local app;
    # nothing should be reachable from the LAN. (Security review C4.)
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    api_prefix: str = "/api/v1"
    # CORS: the app is same-origin server-rendered; only the app's own origin.
    cors_origins: list[str] = ["http://127.0.0.1:8000", "http://localhost:8000"]

    # Security
    secret_key: SecretStr = Field(default=SecretStr(_DEFAULT_SECRET))
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Local LLM (Ollama) — the default engine. No key required.
    ollama_base_url: str = "http://localhost:11434"
    local_llm_model: str = "qwen2.5:7b"
    local_llm_temperature: float = 0.1
    local_llm_num_ctx: int = 8192
    local_llm_keep_alive: str = "30m"

    # Matter vault (encrypted local storage)
    vault_dir: Path = Field(default_factory=_default_vault_dir)

    # Optional redacted-cloud provider (Euri). Disabled by default; no PII may
    # leave the machine until the (future) redaction pipeline + approval exist.
    cloud_llm_enabled: bool = False
    euri_api_key: SecretStr | None = None
    euri_base_url: str | None = None

    # Optional legal-research APIs (no user PII is ever sent to these).
    courtlistener_api_token: SecretStr | None = None
    tavily_api_key: SecretStr | None = None

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | list[str]) -> str | list[str]:
        """Parse CORS origins from a comma-separated string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @model_validator(mode="after")
    def _enforce_secure_defaults(self) -> "Settings":
        """Refuse to run with the shipped placeholder secret outside development."""
        if (
            self.environment != "development"
            and self.secret_key.get_secret_value() == _DEFAULT_SECRET
        ):
            raise ValueError(
                "secret_key is still the shipped default. Set SECRET_KEY to a "
                f"unique value before running in {self.environment!r}."
            )
        return self

    @property
    def is_production(self) -> bool:
        """Check if running in a production environment."""
        return self.environment == "production"

    @property
    def local_only(self) -> bool:
        """True when nothing can leave the machine.

        Gated on the explicit enable flag, not merely whether a key is stored —
        a disabled key cannot send anything. This is the default posture and is
        surfaced in the UI. (In this v1 there is no cloud code path at all.)
        """
        return not self.cloud_llm_enabled


@lru_cache
def get_settings() -> Settings:
    """Get a cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()
