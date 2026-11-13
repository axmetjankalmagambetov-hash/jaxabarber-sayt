"""Build a master's site and open it locally WITH the hidden editor: python preview.py [slug] [port]

    -> http://localhost:8010/  (/qq/, /ru/); 3 taps on the round logo (or #tahrir) opens the editor login.

Default slug "jaxabarber", default port 8010. Rebuild = restart this script. The same WSGI app as on Vercel
(sayt_app.py) renders the pages; the editor's data lives in ustalar/<slug>/overrides.local.json (git-ignored).
Local accounts and the session secret come from .env.local (git-ignored), made by:
    python tools/parol.py --local
"""
import json
import os
import socketserver
import sys
from pathlib import Path
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

from build import ROOT, build
from content import FileStore
from sayt_app import make_app


class ThreadingServer(socketserver.ThreadingMixIn, WSGIServer):
    daemon_threads = True


class QuietHandler(WSGIRequestHandler):
    def log_message(self, *args) -> None:  # one line per request is noise with 240 frames
        pass


def local_env() -> dict:
    env = dict(os.environ)
    path = ROOT / ".env.local"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                env[key.strip()] = value.strip()
    return env


def main() -> None:
    slug = sys.argv[1] if len(sys.argv) > 1 else "jaxabarber"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8010
    out = build(slug, editor=True)
    site = json.loads((out / "api" / "_sayt" / "site.json").read_text(encoding="utf-8"))
    store = FileStore(ROOT / "ustalar" / slug / "overrides.local.json")
    app = make_app(ROOT / "ustalar" / slug / "data.json", site, static_dir=out, store=store, env=local_env())
    with make_server("127.0.0.1", port, app, server_class=ThreadingServer, handler_class=QuietHandler) as server:
        print(f"{slug}: http://localhost:{port}/  (/qq/, /ru/)", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
