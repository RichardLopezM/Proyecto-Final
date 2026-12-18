# src/orders_platform/infrastructure/settings.py
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class PlatformSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ORDERS_",
        env_file=".env",
        env_file_encoding="utf-8",
        secrets_dir="/run/secrets",
        extra="ignore",
    )

    env: Literal["development", "staging", "production"] = "development"
    backend: Literal["memory", "sql"] = "memory"
    api_token: SecretStr = Field(
        default=SecretStr("dev-local-token-change-in-production-32chars"),
        min_length=32,
    )
    database_url: SecretStr = Field(default=SecretStr("sqlite:///./orders_platform.db"))
    allowed_hosts: list[str] = Field(default=["127.0.0.1", "localhost", "testserver"])

    @property
    def is_production(self) -> bool:
        return self.env == "production"


@lru_cache(maxsize=1)
def get_settings() -> PlatformSettings:
    return PlatformSettings()