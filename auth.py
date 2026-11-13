"""Who may open the hidden editor. Everything is checked on the server; the page never holds a password.

- Passwords are stored only as scrypt hashes: "scrypt$<n>$<r>$<p>$<salt>$<hash>" (base64). `tools/parol.py` makes one
  from a password the owner types; Claude never sees or stores a real password.
- Two accounts per site: the master (EDITOR_LOGIN / EDITOR_PASSWORD_HASH) and the platform owner (OWNER_LOGIN /
  OWNER_PASSWORD_HASH, for support: password reset, turning a sample page into a real one). A password the master
  changes in the editor is kept in the store and wins over the env var; the owner can reset it.
- A session is a signed cookie (HMAC-SHA256 with SESSION_SECRET), HttpOnly, SameSite=Strict, Secure (except on
  localhost), 12 hours. Writes also check the Origin header.
- 5 wrong passwords for one login from one address -> 15 minutes locked.
"""
import base64
import hashlib
import hmac
import json
import os
import time

SESSION_HOURS = 12
MAX_FAILS, LOCK_SECONDS = 5, 15 * 60
COOKIE = "sayt_s"


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def hash_password(password: str, n: int = 2 ** 14, r: int = 8, p: int = 1) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p, dklen=32)
    return f"scrypt${n}${r}${p}${_b64(salt)}${_b64(digest)}"


def check_password(password: str, stored: str | None) -> bool:
    try:
        kind, n, r, p, salt, digest = (stored or "").split("$")
        if kind != "scrypt":
            return False
        test = hashlib.scrypt(password.encode(), salt=_unb64(salt), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(test, _unb64(digest))
    except (ValueError, TypeError):
        return False


def make_session(user: str, role: str, secret: str, now: float | None = None) -> str:
    body = _b64(json.dumps({"u": user, "r": role, "e": int((now or time.time()) + SESSION_HOURS * 3600)}).encode())
    sign = _b64(hmac.new(secret.encode(), body.encode(), hashlib.sha256).digest())
    return f"{body}.{sign}"


def read_session(token: str | None, secret: str | None, now: float | None = None) -> dict | None:
    if not token or not secret or "." not in token:
        return None
    body, sign = token.rsplit(".", 1)
    good = _b64(hmac.new(secret.encode(), body.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(sign, good):
        return None
    try:
        data = json.loads(_unb64(body))
    except ValueError:
        return None
    return data if data.get("e", 0) > (now or time.time()) else None


def accounts(env, store, slug: str) -> dict:
    """login -> (role, password hash). The master's own new password (in the store) wins over the env var."""
    out = {}
    if env.get("OWNER_LOGIN") and env.get("OWNER_PASSWORD_HASH"):
        out[env["OWNER_LOGIN"].strip().lower()] = ("owner", env["OWNER_PASSWORD_HASH"])
    if env.get("EDITOR_LOGIN"):
        saved = None
        try:
            saved = store.get(f"{slug}:auth") if store else None
        except Exception:  # noqa: BLE001 - the store being down must not lock the master out
            saved = None
        stored = (saved or {}).get("hash") or env.get("EDITOR_PASSWORD_HASH")
        if stored:
            out[env["EDITOR_LOGIN"].strip().lower()] = ("editor", stored)
    return out


def login(env, store, slug: str, user: str, password: str, who: str) -> tuple[str | None, str]:
    """(role or None, message). Counts failures per login + address in the store."""
    user = (user or "").strip().lower()
    key = f"{slug}:fail:{who}:{user}"
    try:
        locked = (store.get(key) or 0) >= MAX_FAILS if store else False
    except Exception:  # noqa: BLE001
        locked = False
    if locked:
        return None, "Koʻp marta notoʻgʻri kiritildi. 15 daqiqadan keyin urinib koʻring."
    role, stored = accounts(env, store, slug).get(user, (None, None))
    if role and check_password(password or "", stored):
        try:
            store.delete(key)
        except Exception:  # noqa: BLE001
            pass
        return role, ""
    if not stored:  # unknown login: still spend the same time, so logins cannot be guessed by timing
        check_password(password or "", hash_password("x", n=2 ** 14))
    try:
        store.incr(key, LOCK_SECONDS)
    except Exception:  # noqa: BLE001
        pass
    return None, "Login yoki parol notoʻgʻri."
