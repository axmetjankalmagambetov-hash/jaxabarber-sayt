"""Stage 7 settings (owner only): validators, merge, and the card shown on the site without a restart."""
import pytest

from admin_helpers import ORIGIN_HEADERS as H, staff_cookie
from test_orders import card_on
from tests_helpers import use_env

pytestmark = pytest.mark.db


@pytest.fixture(autouse=True)
def secret(monkeypatch):
    done = use_env(monkeypatch, SESSION_SECRET="s" * 40)
    yield
    done()


def site_config_reads(monkeypatch, session):
    """/api/site-config reads through its own engine; make it read the test transaction instead."""
    from sqlalchemy import select

    from jaxa_api import models as m
    from jaxa_api.routes import site_config
    from jaxa_api.services.payment_card import payment_card

    async def via_session():
        rows = await session.execute(select(m.Setting.key, m.Setting.value).where(m.Setting.key.in_(
            ("delivery", "legal"))))
        return {**{k: v for k, v in rows}, "card": await payment_card(session)}
    monkeypatch.setattr(site_config, "_settings", via_session)


async def put(client, ck, key, body):
    return await client.put(f"/api/admin/settings/{key}", json=body, headers=H, cookies=ck)


async def test_validators(client, session):
    _, ck = await staff_cookie(session, "owner")
    cases = [
        ("salon", {"phone": "+99890123"}, {"phone": "format"}),
        ("salon", {"map": {"lat": 91, "lon": 0}}, {"map": "range"}),
        ("salon", {"instagram": "https://evil.com/jaxa"}, {"instagram": "format"}),
        ("salon", {"slug": "x"}, {"slug": "not_allowed"}),
        ("delivery", {"fee": -1}, {"fee": "range"}),
        ("delivery", {"enabled": "yes"}, {"enabled": "type"}),
        ("payment_card", {"card": {"number": "8600 1234", "holder": "A"}}, {"number": "format"}),
        ("payment_card", {"card": {"number": "8600123412341234", "holder": ""}}, {"holder": "required"}),
    ]
    for key, body, fields in cases:
        r = await put(client, ck, key, body)
        assert r.status_code == 422 and r.json()["fields"] == fields, (key, body, r.text)
    assert (await put(client, ck, "unknown", {})).status_code == 404


async def test_salon_merge_keeps_internal_fields(client, session):
    _, ck = await staff_cookie(session, "owner")
    r = await put(client, ck, "salon", {"phone": "+998 90 111 22 33", "map": {"lat": 42.46, "lon": 59.6},
                                        "instagram": "https://instagram.com/jaxa_barber"})
    assert r.status_code == 200 and r.json()["phone"] == "+998901112233"
    data = (await client.get("/api/catalog")).json()
    assert data["salon"]["slug"] == "jaxabarber" and data["salon"]["bookingUrl"]


async def test_delivery_fee_reaches_site_config(client, session, monkeypatch):
    site_config_reads(monkeypatch, session)
    _, ck = await staff_cookie(session, "owner")
    assert (await put(client, ck, "delivery", {"fee": 20000, "enabled": False})).status_code == 200
    cfg = (await client.get("/api/site-config")).json()
    assert (cfg["deliveryFee"], cfg["deliveryEnabled"]) == (20000, False)
    assert (await put(client, ck, "delivery", {"fee": None})).json()["fee"] is None


async def test_card_setting_wins_over_env_and_can_turn_off(client, session, monkeypatch):
    card_on(monkeypatch, number="8600111122223333")
    _, ck = await staff_cookie(session, "owner")
    site_config_reads(monkeypatch, session)
    assert (await client.get("/api/site-config")).json()["card"]["number"] == "8600 1111 2222 3333"
    r = await put(client, ck, "payment_card", {"card": {"number": "8600-4444-5555-6666", "holder": "Jaxa B"}})
    assert r.status_code == 200 and r.json()["card"] == {"number": "8600444455556666", "holder": "Jaxa B"}
    assert (await client.get("/api/site-config")).json()["card"] == {"number": "8600 4444 5555 6666",
                                                                     "holder": "Jaxa B"}
    assert (await put(client, ck, "payment_card", {"card": None})).json() == {"card": None}
    assert (await client.get("/api/site-config")).json()["card"] is None  # off, although the env var is set


async def test_settings_owner_only(client, session):
    _, ck = await staff_cookie(session, "manager")
    assert (await put(client, ck, "delivery", {"fee": 1})).status_code == 403
