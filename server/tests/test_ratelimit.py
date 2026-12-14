from datetime import datetime, timedelta, timezone

import pytest
from starlette.requests import Request

from jaxa_api.services.ratelimit import client_key, hit, window_start


def _request(ip: str) -> Request:
    return Request({"type": "http", "headers": [(b"x-real-ip", ip.encode())], "client": ("10.0.0.1", 1234)})


def test_keys_do_not_leak_ip():
    key = client_key(_request("203.0.113.7"), "order")
    assert key.startswith("order:") and len(key) == len("order:") + 16
    assert "203.0.113.7" not in key and "10.0.0.1" not in key
    assert key == client_key(_request("203.0.113.7"), "order")
    assert key != client_key(_request("203.0.113.8"), "order")


def test_window_start_is_aligned():
    now = datetime(2026, 12, 14, 10, 7, 30, tzinfo=timezone.utc)
    assert window_start(now, 600) == datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)


@pytest.mark.db
async def test_limit_then_new_window(session):
    now = datetime(2026, 12, 14, 10, 0, 5, tzinfo=timezone.utc)
    assert [await hit(session, "t:abc", 2, 60, now) for _ in range(3)] == [True, True, False]
    assert await hit(session, "t:other", 2, 60, now) is True
    assert await hit(session, "t:abc", 2, 60, now + timedelta(seconds=60)) is True
