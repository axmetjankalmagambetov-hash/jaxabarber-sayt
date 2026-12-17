"""The media bucket (Livops S3). Keys and secrets come from the environment only; boto3 runs in a worker thread."""
from __future__ import annotations

import asyncio
from functools import lru_cache
from typing import Any

from ..config import get_settings

CACHE = "public, max-age=31536000, immutable"


@lru_cache(maxsize=1)
def _client() -> Any:
    import boto3
    from botocore.config import Config

    s = get_settings()
    return boto3.client(
        "s3", endpoint_url=s.s3_endpoint_url, region_name=s.s3_region or "auto",
        aws_access_key_id=s.s3_access_key_id, aws_secret_access_key=s.s3_secret_access_key,
        config=Config(s3={"addressing_style": "path" if s.s3_force_path_style else "auto"},
                      retries={"max_attempts": 3}, connect_timeout=5, read_timeout=20),
    )


def _put(key: str, data: bytes, content_type: str) -> None:
    _client().put_object(Bucket=get_settings().s3_bucket, Key=key, Body=data, ContentType=content_type,
                         CacheControl=CACHE)


async def put(key: str, data: bytes, content_type: str = "image/webp") -> None:
    await asyncio.to_thread(_put, key, data, content_type)


def public_url(key: str) -> str:
    return f"{get_settings().s3_public_base_url.rstrip('/')}/{key}"
