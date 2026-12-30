"""Application settings, loaded from environment variables prefixed with ``TAPAAL_``."""

from enum import StrEnum
from functools import lru_cache
from typing import Literal

from cryptography.fernet import MultiFernet
from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from tapaal.core.crypto import build_multi_fernet, derive_fernet_key, parse_key_list


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="TAPAAL_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: Environment = Environment.DEVELOPMENT
    log_level: str = "INFO"
    log_format: Literal["text", "json"] = Field(
        default_factory=lambda data: "json" if data.get("env") == Environment.PRODUCTION else "text"
    )
    database_url: str = "postgresql+asyncpg://tapaal:tapaal@localhost:5432/tapaal"
    admin_api_key: SecretStr = Field(min_length=16)
    encryption_keys: SecretStr | None = None
    max_body_bytes: int = Field(default=1_048_576, gt=0)
    allow_private_destinations: bool = False
    worker_enabled: bool = True
    worker_batch_size: int = Field(default=25, ge=1, le=500)
    worker_poll_seconds: float = Field(default=1.0, gt=0.0, le=60.0)
    default_retention_days: int = Field(default=30, ge=0, le=3650)
    ingest_rps: float = Field(default=50.0, ge=0.0, le=100_000.0)
    ingest_burst: int = Field(default=100, ge=1, le=1_000_000)

    @model_validator(mode="after")
    def _validate_encryption_keys(self) -> "Settings":
        raw = self.encryption_keys.get_secret_value() if self.encryption_keys else ""
        keys = parse_key_list(raw)
        if self.env == Environment.PRODUCTION and not keys:
            raise ValueError("TAPAAL_ENCRYPTION_KEYS is required when TAPAAL_ENV=production")
        if keys:
            build_multi_fernet(keys)
        return self

    def get_cipher(self) -> MultiFernet:
        raw = self.encryption_keys.get_secret_value() if self.encryption_keys else ""
        keys: list[str | bytes] = list(parse_key_list(raw))
        if not keys:
            keys = [derive_fernet_key(self.admin_api_key.get_secret_value())]
        return build_multi_fernet(keys)

    @property
    def docs_enabled(self) -> bool:
        return self.env != Environment.PRODUCTION


@lru_cache
def get_settings() -> Settings:
    """Return the cached settings instance. Use as a FastAPI dependency."""
    return Settings()  # values come from the environment / .env
