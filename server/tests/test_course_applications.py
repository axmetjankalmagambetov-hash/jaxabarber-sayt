"""POST /api/course-applications against the test database (GitHub Actions)."""
import uuid

import pytest
from sqlalchemy import select

from jaxa_api import models as m
from test_orders import HEADERS

pytestmark = pytest.mark.db


def app_body(**changes) -> dict:
    return {"courseId": "course-skin-fade-pro", "name": "Ǵayrat", "phone": "90 123 45 67", "comment": "",
            "lang": "qq", "consent": True, "idempotencyKey": str(uuid.uuid4()), **changes}


async def post(client, body, **headers):
    return await client.post("/api/course-applications", json=body, headers={**HEADERS, **headers})


async def test_happy_path_and_outbox(client, session):
    r = await post(client, app_body())
    assert r.status_code == 201 and r.json() == {"ok": True}
    row = (await session.execute(select(m.CourseApplication).order_by(m.CourseApplication.id.desc()).limit(1))
           ).scalar_one()
    assert (row.name, row.phone, row.status, row.lang) == ("Ǵayrat", "+998901234567", "new", "qq")
    outbox = (await session.execute(select(m.NotifyOutbox).order_by(m.NotifyOutbox.id.desc()).limit(1))).scalar_one()
    assert outbox.kind == "course_application"
    assert outbox.payload == {"applicationId": row.id, "courseSlug": "course-skin-fade-pro"}


async def test_validation(client):
    r = await post(client, app_body(name="A", phone="123", consent=False))
    assert r.status_code == 422 and set(r.json()["fields"]) == {"name", "phone", "consent"}


async def test_unknown_course(client):
    r = await post(client, app_body(courseId="no-such-course"))
    assert r.status_code == 422 and r.json() == {"error": "item_unavailable", "items": ["no-such-course"]}


async def test_idempotent_replay_and_conflict(client, session):
    body = app_body()
    assert (await post(client, body)).status_code == 201
    assert (await post(client, body)).status_code == 200
    assert (await post(client, {**body, "comment": "boshqa"})).status_code == 409
    n = (await session.execute(select(m.CourseApplication).where(
        m.CourseApplication.idempotency_key == body["idempotencyKey"]))).scalars().all()
    assert len(n) == 1


async def test_rate_limit(client):
    for _ in range(3):
        assert (await post(client, app_body())).status_code == 201
    r = await post(client, app_body())
    assert r.status_code == 429 and r.json()["error"] == "rate_limited"


async def test_bad_origin(client):
    assert (await post(client, app_body(), Origin="https://evil.example")).status_code == 403
