"""Make the editor's login data. The password is typed here by the owner and never shown or stored in plain text.

    python tools/parol.py --vercel [slug]   -> writes the login, the password HASH and a session secret straight into
                                               the Vercel project of dist/<slug> (production; secrets stay hidden)
    python tools/parol.py --vercel --owner  -> the same for the owner's own account (OWNER_LOGIN / OWNER_PASSWORD_HASH)
    python tools/parol.py --local           -> writes .env.local (git-ignored) for preview.py
    python tools/parol.py                   -> only prints the lines (to paste into Vercel by hand)

Vercel env vars: EDITOR_LOGIN, EDITOR_PASSWORD_HASH, SESSION_SECRET (+ OWNER_LOGIN, OWNER_PASSWORD_HASH), and the
store's UPSTASH_REDIS_REST_URL / _TOKEN or KV_REST_API_URL / _TOKEN (added by the Upstash integration itself).
Run `python build.py <slug> --editor` and deploy afterwards: env vars reach a deployment only when it is built.
"""
import getpass
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from auth import hash_password  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def ask_password() -> str:
    while True:
        first = getpass.getpass("Parol (kamida 10 ta belgi, ekranda koʻrinmaydi): ")
        if len(first) < 10:
            print("Juda qisqa.")
            continue
        if getpass.getpass("Yana bir marta: ") != first:
            print("Mos kelmadi.")
            continue
        return first


def to_vercel(slug: str, values: dict[str, tuple[str, bool]]) -> None:
    """vercel env add NAME --environment production --force, the value through stdin (never on the command line)."""
    folder = ROOT / "dist" / slug
    if not (folder / ".vercel" / "project.json").exists():
        raise SystemExit(f"{folder} Vercel loyihasiga bogʻlanmagan (npx vercel link).")
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    if not npx:
        raise SystemExit("npx topilmadi (Node.js kerak).")
    for name, (value, secret) in values.items():
        command = [npx, "vercel", "env", "add", name, "--environment", "production", "--force",
                   "--sensitive" if secret else "--no-sensitive"]
        done = subprocess.run(command, input=value, text=True, cwd=folder, capture_output=True)
        if done.returncode:
            raise SystemExit(f"{name}: yozilmadi\n{done.stderr.strip()[-400:]}")
        print(f"  {name} ✓")


def main() -> None:
    args = sys.argv[1:]
    role = "OWNER" if "--owner" in args else "EDITOR"
    login = input(f"{'Egasi' if role == 'OWNER' else 'Usta'} logini: ").strip().lower()
    hashed = hash_password(ask_password())
    secret = secrets.token_urlsafe(32)
    if "--vercel" in args:
        rest = [a for a in args if not a.startswith("--")]
        values = {f"{role}_LOGIN": (login, False), f"{role}_PASSWORD_HASH": (hashed, True)}
        if role == "EDITOR":
            values["SESSION_SECRET"] = (secret, True)  # a new secret also logs everybody out: fine
        to_vercel(rest[0] if rest else "jaxabarber", values)
        print("Tayyor. Endi sayt qayta yigʻilib chiqarilishi kerak (build.py --editor, keyin deploy).")
        return
    if "--local" in args:
        path = ROOT / ".env.local"
        lines = [line for line in (path.read_text(encoding="utf-8").splitlines() if path.exists() else [])
                 if not line.startswith((f"{role}_LOGIN=", f"{role}_PASSWORD_HASH="))]
        if not any(line.startswith("SESSION_SECRET=") for line in lines):
            lines.append(f"SESSION_SECRET={secret}")
        lines += [f"{role}_LOGIN={login}", f"{role}_PASSWORD_HASH={hashed}"]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Yozildi: {path}")
        return
    print(f"\n{role}_LOGIN={login}\n{role}_PASSWORD_HASH={hashed}")
    print(f"SESSION_SECRET={secret}   (faqat bir marta, hamma akkauntlar uchun bitta)")


if __name__ == "__main__":
    main()
