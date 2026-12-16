"""Stage 7 audit_log: personal values masked, card numbers keep the last 4 digits only."""
import pytest

from jaxa_api.services import audit
from admin_helpers import ORIGIN_HEADERS as H, staff_cookie
from tests_helpers import use_env


def test_audit_masks_personal_fields():
    personal = frozenset({"name", "phone", "address"})
    diff = audit.changes({"name": "Ali", "phone": "+998901112233", "role": "master"},
                         {"name": "Vali", "phone": "+998901112244", "role": "manager"}, personal)
    assert diff == {"name": {"from": "***", "to": "***"}, "phone": {"from": "***", "to": "***"},
                    "role": {"from": "master", "to": "manager"}}
    card = audit.mask({"card": {"from": None, "to": {"number": "8600123412341234", "holder": "ALI"}}}, None,
                      frozenset({"holder"}))
    assert card == {"card": {"from": None, "to": {"number": "****1234", "holder": "***"}}}


def test_public_names_not_masked():
    diff = audit.changes({"name": {"qq": "Eski"}}, {"name": {"qq": "Jańa"}})
    assert diff == {"name": {"from": {"qq": "Eski"}, "to": {"qq": "Jańa"}}}


def test_unchanged_fields_left_out():
    assert audit.changes({"price": 1, "stock": 2}, {"price": 1, "stock": 3}) == {"stock": {"from": 2, "to": 3}}


@pytest.fixture
def secret(monkeypatch):
    done = use_env(monkeypatch, SESSION_SECRET="s" * 40)
    yield
    done()


@pytest.mark.db
async def test_every_write_audited(client, session, secret):
    """One audit row per successful write of each kind of admin write; a refused write leaves none."""
    from sqlalchemy import func, select

    from jaxa_api import models as m
    sid, ck = await staff_cookie(session, "owner")

    async def n() -> int:
        return (await session.execute(select(func.count()).select_from(m.AuditLog)
                                      .where(m.AuditLog.staff_id == sid))).scalar_one()

    writes = [
        ("POST", "/api/admin/categories", {"kind": "product", "slug": "sinov", "name": {"qq": "Sınaq"}}),
        ("PUT", "/api/admin/settings/delivery", {"fee": 15000}),
        ("PUT", "/api/admin/settings/payment_card", {"card": {"number": "8600 1234 1234 9876", "holder": "A B"}}),
        ("PUT", "/api/admin/settings/legal", {"businessName": "YaTT Namuna"}),
    ]
    for method, url, body in writes:
        before = await n()
        r = await client.request(method, url, json=body, headers=H, cookies=ck)
        assert r.status_code in (200, 201), (url, r.text)
        assert await n() == before + 1, url
    before = await n()
    r = await client.put("/api/admin/settings/delivery", json={"fee": -5}, headers=H, cookies=ck)
    assert r.status_code == 422 and await n() == before
    last = (await session.execute(select(m.AuditLog).where(m.AuditLog.entity_id == "payment_card")
                                  .order_by(m.AuditLog.id.desc()).limit(1))).scalar_one()
    assert "8600" not in str(last.diff) and "9876" in str(last.diff) and "A B" not in str(last.diff)
