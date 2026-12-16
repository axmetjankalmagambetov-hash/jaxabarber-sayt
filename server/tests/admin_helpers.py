"""Staff sessions and small lookups for the admin tests (stage 7)."""
from __future__ import annotations

import itertools

from sqlalchemy import insert, select

from jaxa_api import models as m
from jaxa_api.services import auth
from test_orders import HEADERS as ORIGIN_HEADERS  # noqa: F401  (re-exported)

_tg = itertools.count(970_000)


async def customer_cookie(session, name: str = "Mijoz Test", phone: str = "+998901110000") -> tuple[int, dict]:
    tg_id = next(_tg)
    cid = (await session.execute(insert(m.Customer).values(tg_id=tg_id, name=name, phone=phone, lang="qq")
                                 .returning(m.Customer.id))).scalar_one()
    return cid, {"jb_session": await auth.create_session(session, cid)}


async def staff_cookie(session, role: str, master_slug: str | None = None, active: bool = True) -> tuple[int, dict]:
    """A logged-in staff member; returns (staff id, cookies)."""
    cid, cookies = await customer_cookie(session, name=f"Xodim {role}")
    tg_id = (await session.execute(select(m.Customer.tg_id).where(m.Customer.id == cid))).scalar_one()
    master_id = await id_of(session, m.Master, master_slug) if master_slug else None
    sid = (await session.execute(insert(m.Staff).values(tg_id=tg_id, name=f"Xodim {role}", role=role,
                                                        master_id=master_id, active=active)
                                 .returning(m.Staff.id))).scalar_one()
    await session.commit()
    return sid, cookies


async def id_of(session, model, slug: str) -> int:
    return (await session.execute(select(model.id).where(model.slug == slug))).scalar_one()


async def audit_rows(session, entity: str, entity_id) -> list:
    return list((await session.execute(select(m.AuditLog).where(m.AuditLog.entity == entity,
                                                                 m.AuditLog.entity_id == str(entity_id))
                                       .order_by(m.AuditLog.id))).scalars())
