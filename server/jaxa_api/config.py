"""Settings from the environment (or the repo's .env). Only names live in code; values live in .env / Livops."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal, Optional

from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
REQUIRED = ("APP_ENV", "DATABASE_URL")


class ConfigError(RuntimeError):
    """A required setting is missing or wrong. The message names the variable, never its value."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", env_file_encoding="utf-8", extra="ignore")

    app_env: Literal["local", "test", "production"]
    database_url: str
    database_url_direct: str = ""  # migrations and scripts; empty = same as DATABASE_URL
    s3_endpoint_url: str = ""
    s3_region: str = ""
    s3_bucket: str = ""
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""
    s3_public_base_url: str = ""
    site_url: str = ""
    session_secret: str = ""
    bot_api_url: str = ""
    bot_shared_secret: str = ""
    bot_username: str = ""
    serve_static: bool = False  # SERVE_STATIC=1: this app also serves web/obsidian-ice-design at / (local, Livops)
    trusted_ip_header: str = "x-real-ip"  # the header the host puts the client IP in (Vercel: x-real-ip)
    git_sha: Optional[str] = None  # set by the host if it has one; /api/health shows it

    @property
    def async_database_url(self) -> str:
        return asyncpg_url(self.database_url)

    @property
    def async_direct_url(self) -> str:
        return asyncpg_url(self.database_url_direct or self.database_url)


def asyncpg_url(url: str) -> str:
    """postgres:// and postgresql:// (what hosts hand out) -> postgresql+asyncpg://."""
    for prefix in ("postgresql+asyncpg://", "postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+asyncpg://" + url[len(prefix):]
    raise ConfigError("DATABASE_URL must start with postgresql:// or postgres://")


def load_settings(**kwargs) -> Settings:
    """kwargs go to Settings(), e.g. _env_file=None in tests."""
    try:
        settings = Settings(**kwargs)
    except ValidationError as exc:
        names = sorted({str(err["loc"][0]).upper() for err in exc.errors() if err.get("loc")})
        missing = [n for n in names if n in REQUIRED and not os.environ.get(n)]
        if missing:
            raise ConfigError("Missing required environment variable: " + ", ".join(missing)) from None
        raise ConfigError("Invalid environment variable: " + ", ".join(names)) from None
    if not settings.database_url.strip():
        raise ConfigError("Missing required environment variable: DATABASE_URL")
    settings.async_database_url  # noqa: B018  (fail fast on a bad scheme)
    return settings


@lru_cache
def get_settings() -> Settings:
    return load_settings()
