"""Settings from the environment (or the repo's .env). Only names live in code; values live in .env / Livops."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal, Optional

from pydantic import AliasChoices, Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
REQUIRED = ("APP_ENV", "DATABASE_URL")


class ConfigError(RuntimeError):
    """A required setting is missing or wrong. The message names the variable, never its value."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", env_file_encoding="utf-8", extra="ignore",
                                      populate_by_name=True)

    app_env: Literal["local", "test", "production"]
    database_url: str
    database_url_direct: str = ""  # migrations and scripts; empty = same as DATABASE_URL
    # media bucket (stage 7). Livops writes S3_ENDPOINT / S3_ACCESS_KEY / S3_SECRET_KEY / S3_PUBLIC_URL itself: both
    # spellings are read, the longer (our own) one wins.
    s3_endpoint_url: str = Field("", validation_alias=AliasChoices("S3_ENDPOINT_URL", "S3_ENDPOINT"))
    s3_region: str = ""
    s3_bucket: str = ""
    s3_access_key_id: str = Field("", validation_alias=AliasChoices("S3_ACCESS_KEY_ID", "S3_ACCESS_KEY"))
    s3_secret_access_key: str = Field("", validation_alias=AliasChoices("S3_SECRET_ACCESS_KEY", "S3_SECRET_KEY"))
    s3_public_base_url: str = Field("", validation_alias=AliasChoices("S3_PUBLIC_BASE_URL", "S3_PUBLIC_URL"))
    s3_force_path_style: bool = False
    site_url: str = ""
    session_secret: str = ""
    bot_api_url: str = ""
    bot_shared_secret: str = ""
    bot_username: str = ""
    sales_bot_token: str = ""  # empty = the sales bot is OFF (webhook 404, outbox waits)
    sales_bot_username: str = ""  # without @
    tg_webhook_secret: str = ""  # >= 32 chars; Telegram sends it in X-Telegram-Bot-Api-Secret-Token
    api_public_url: str = ""  # the API's https origin (webhook address)
    owner_tg_id: Optional[int] = None
    pay_card_number: str = ""  # card for transfers (stage 5b); empty = the card option is off (cash only)
    pay_card_holder: str = ""  # the first owner; others are invited from the bot
    serve_static: bool = False  # SERVE_STATIC=1: this app also serves web/obsidian-ice-design at / (local, Livops)
    trusted_ip_header: str = "x-real-ip"  # the header the host puts the client IP in (Vercel: x-real-ip)
    git_sha: Optional[str] = None  # set by the host if it has one; /api/health shows it

    @property
    def media_on(self) -> bool:
        return all(x.strip() for x in (self.s3_endpoint_url, self.s3_bucket, self.s3_access_key_id,
                                         self.s3_secret_access_key, self.s3_public_base_url))

    @property
    def sales_bot_on(self) -> bool:
        return bool(self.sales_bot_token.strip())

    @property
    def card_digits(self) -> str:
        return "".join(ch for ch in self.pay_card_number if ch.isdigit())

    @property
    def card_on(self) -> bool:
        return len(self.card_digits) >= 12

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
    if settings.sales_bot_on and len(settings.tg_webhook_secret.strip()) < 32:
        raise ConfigError("Invalid environment variable: TG_WEBHOOK_SECRET (needs 32+ characters with SALES_BOT_TOKEN)")
    return settings


@lru_cache
def get_settings() -> Settings:
    return load_settings()
