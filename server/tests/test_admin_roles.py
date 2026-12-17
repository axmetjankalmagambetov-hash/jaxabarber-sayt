"""Stage 7 role matrix: every admin endpoint x {anon, customer, master(own), master(other), manager, owner}."""
import pytest
from fastapi.routing import APIRoute

from jaxa_api import models as m
from jaxa_api.config import get_settings
from jaxa_api.main import ADMIN_ROUTERS, create_app
from admin_helpers import ORIGIN_HEADERS, customer_cookie, id_of, staff_cookie
from tests_helpers import use_env


def _api_routes(app):
    out = []
    for r in app.routes:
        if isinstance(r, APIRoute):
            out.append(r)
        elif hasattr(r, "original_router"):  # FastAPI >= 0.16x keeps included routers whole
            out += [x for x in r.original_router.routes if isinstance(x, APIRoute)]
    return out


def _has_role_check(dependant) -> bool:
    return any(getattr(d.call, "admin_roles", None) for d in dependant.dependencies) or any(
        _has_role_check(d) for d in dependant.dependencies)


def test_every_admin_route_has_require_role():
    app = create_app(get_settings())
    admin = [r for r in _api_routes(app) if r.path.startswith("/api/admin")]
    assert len(admin) >= 30
    missing = [f"{sorted(r.methods)} {r.path}" for r in admin if not _has_role_check(r.dependant)]
    assert missing == []
    in_routers = {id(r) for router in ADMIN_ROUTERS for r in router.routes}
    assert all(id(r) in in_routers for r in admin)


def test_admin_writes_need_json_and_origin():
    """Every non-GET admin route declares same_origin_json (CSRF)."""
    from jaxa_api.routes.guard import same_origin_image, same_origin_json
    app = create_app(get_settings())
    for r in _api_routes(app):
        if r.path.startswith("/api/admin") and r.methods - {"GET", "HEAD"}:
            guards = {same_origin_image} if r.path == "/api/admin/media" else {same_origin_json}
            assert any(d.call in guards for d in r.dependant.dependencies), r.path


ROLES = ("anon", "customer", "master_own", "master_other", "manager", "owner")
O, MG, MO = "owner", "manager", "master_own"

# (method, path, body, roles that pass the role check); {own}/{other} = master ids, {p} product, {b} bundle,
# {svc_own}/{svc_other} = master services, {work_own}/{work_other}, {course}
MATRIX = [
    ("GET", "/api/admin/products/{p}/media", None, {O, MG}),
    ("PUT", "/api/admin/products/{p}/gallery", {"photos": []}, {O, MG}),
    ("POST", "/api/admin/products/{p}/spin", {"frames": []}, {O, MG}),
    ("DELETE", "/api/admin/products/{p}/spin", {}, {O, MG}),
    ("GET", "/api/admin/stats", None, {O, MG}),
    ("GET", "/api/admin/masters", None, {O, MO, "master_other"}),
    ("PATCH", "/api/admin/masters/{own}", {"schedule": "10-20"}, {O, MO}),
    ("PATCH", "/api/admin/masters/{other}", {"schedule": "10-20"}, {O}),
    ("POST", "/api/admin/masters", {"slug": "yangi-usta", "name": "Yangi"}, {O}),
    ("GET", "/api/admin/services", None, {O, MO, "master_other"}),
    ("PATCH", "/api/admin/services/{svc_own}", {"price": 55000}, {O, MO}),
    ("PATCH", "/api/admin/services/{svc_other}", {"price": 55000}, {O}),
    ("GET", "/api/admin/works", None, {O, MO, "master_other"}),
    ("PATCH", "/api/admin/works/{work_other}", {"durationMin": 30}, {O}),
    ("GET", "/api/admin/products", None, {O, MG}),
    ("PATCH", "/api/admin/products/{p}", {"stockCount": 9}, {O, MG}),
    ("GET", "/api/admin/categories", None, {O, MG, MO, "master_other"}),  # masters pick a work category
    ("POST", "/api/admin/categories", {"kind": "work", "slug": "yangi-kat"}, {O, MG}),
    ("GET", "/api/admin/bundles", None, {O, MG}),
    ("GET", "/api/admin/bundles/{b}/price", None, {O, MG}),
    ("GET", "/api/admin/courses", None, {O, MG}),
    ("GET", "/api/admin/orders", None, {O, MG}),
    ("GET", "/api/admin/course-applications", None, {O, MG}),
    ("GET", "/api/admin/reviews", None, {O, MG, MO, "master_other"}),
    ("GET", "/api/admin/staff", None, {O}),
    ("GET", "/api/admin/staff/candidates", None, {O}),
    ("GET", "/api/admin/settings", None, {O}),
    ("PUT", "/api/admin/settings/delivery", {"enabled": True}, {O}),
]
# rows of another master answer 404 to a master (no hint they exist), not 403: azamat's rows for the other
# master, dawlet's rows for both masters
SCOPE_404 = {("PATCH", "/api/admin/masters/{own}"), ("PATCH", "/api/admin/services/{svc_own}"),
             ("PATCH", "/api/admin/masters/{other}"), ("PATCH", "/api/admin/services/{svc_other}"),
             ("PATCH", "/api/admin/works/{work_other}")}


@pytest.fixture(autouse=True)
def secret(monkeypatch):
    done = use_env(monkeypatch, SESSION_SECRET="s" * 40)
    yield
    done()


@pytest.mark.db
@pytest.mark.parametrize("method,path,body,allowed", MATRIX, ids=[f"{x[0]} {x[1]}" for x in MATRIX])
async def test_matrix(client, session, method, path, body, allowed):
    from sqlalchemy import select
    ids = {"own": await id_of(session, m.Master, "azamat"), "other": await id_of(session, m.Master, "dawlet"),
           "p": await id_of(session, m.Product, "carbon-shampoo"),
           "b": await id_of(session, m.Bundle, "bundle-fade-styling"),
           "work_other": await id_of(session, m.MasterWork, "work-beard-taper")}
    for key, master in (("svc_own", ids["own"]), ("svc_other", ids["other"])):
        ids[key] = (await session.execute(select(m.MasterService.id).where(m.MasterService.master_id == master)
                                          .limit(1))).scalar_one()
    cookies = {"anon": {}, "customer": (await customer_cookie(session))[1]}
    for role, (r, slug) in {"master_own": ("master", "azamat"), "master_other": ("master", "jaxa"),
                            "manager": ("manager", None), "owner": ("owner", None)}.items():
        cookies[role] = (await staff_cookie(session, r, slug))[1]
    url = path.format(**ids)
    for role in ROLES:
        kw = {"cookies": cookies[role], "headers": ORIGIN_HEADERS}
        if body is not None:
            kw["json"] = body
        resp = await client.request(method, url, **kw)
        if role == "anon":
            expected = {401}
        elif role in allowed:
            expected = None
        elif role.startswith("master") and (method, path) in SCOPE_404:
            expected = {404}
        else:
            expected = {403}
        if expected is None:
            assert resp.status_code not in (401, 403) and resp.status_code < 500, (role, resp.status_code, resp.text)
        else:
            assert resp.status_code in expected, (role, resp.status_code, resp.text)


@pytest.mark.db
async def test_master_gets_404_for_other_masters_rows(client, session):
    other = await id_of(session, m.Master, "dawlet")
    _, ck = await staff_cookie(session, "master", "azamat")
    r = await client.patch(f"/api/admin/masters/{other}", json={"schedule": "x"}, headers=ORIGIN_HEADERS, cookies=ck)
    assert r.status_code == 404


@pytest.mark.db
async def test_inactive_staff_refused(client, session):
    _, ck = await staff_cookie(session, "owner", active=False)
    assert (await client.get("/api/admin/products", cookies=ck)).status_code == 403
    r = await client.get("/api/admin/products")
    assert r.status_code == 401 and r.json() == {"error": "unauthorized"}
    _, ck = await customer_cookie(session)
    r = await client.get("/api/admin/products", cookies=ck)
    assert r.status_code == 403 and r.json() == {"error": "forbidden"}
