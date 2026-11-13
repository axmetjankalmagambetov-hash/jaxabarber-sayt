"""Make the editor's login data. The password is typed here by the owner and never shown or stored in plain text.

    python tools/parol.py            -> prints EDITOR_PASSWORD_HASH=... and a SESSION_SECRET for Vercel's env vars
    python tools/parol.py --owner    -> the same for the owner's account (OWNER_PASSWORD_HASH)
    python tools/parol.py --local    -> writes .env.local (git-ignored) for preview.py: login, hash, session secret

On Vercel (project settings -> Environment Variables): EDITOR_LOGIN, EDITOR_PASSWORD_HASH, SESSION_SECRET
(+ OWNER_LOGIN, OWNER_PASSWORD_HASH), and the store's UPSTASH_REDIS_REST_URL / _TOKEN (or KV_REST_API_URL / _TOKEN).
"""
import getpass
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from auth import hash_password  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def ask_password() -> str:
    while True:
        first = getpass.getpass("Parol (kamida 10 ta belgi): ")
        if len(first) < 10:
            print("Juda qisqa.")
            continue
        if getpass.getpass("Yana bir marta: ") != first:
            print("Mos kelmadi.")
            continue
        return first


def main() -> None:
    args = sys.argv[1:]
    role = "OWNER" if "--owner" in args else "EDITOR"
    login = input(f"{'Egasi' if role == 'OWNER' else 'Usta'} logini: ").strip().lower()
    hashed = hash_password(ask_password())
    secret = secrets.token_urlsafe(32)
    if "--local" in args:
        path = ROOT / ".env.local"
        lines = [l for l in (path.read_text(encoding="utf-8").splitlines() if path.exists() else [])
                 if not l.startswith((f"{role}_LOGIN=", f"{role}_PASSWORD_HASH="))]
        if not any(l.startswith("SESSION_SECRET=") for l in lines):
            lines.append(f"SESSION_SECRET={secret}")
        lines += [f"{role}_LOGIN={login}", f"{role}_PASSWORD_HASH={hashed}"]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Yozildi: {path}")
        return
    print(f"\n{role}_LOGIN={login}\n{role}_PASSWORD_HASH={hashed}")
    print(f"SESSION_SECRET={secret}   (faqat bir marta, hamma akkauntlar uchun bitta)")


if __name__ == "__main__":
    main()
