"""Build a master's site and open it locally: python preview.py [slug] [port]  ->  http://localhost:8010/

Default slug "jaxabarber", default port 8010. Rebuild = restart this script.
"""
import functools
import http.server
import sys

from build import build


def main() -> None:
    slug = sys.argv[1] if len(sys.argv) > 1 else "jaxabarber"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8010
    out = build(slug)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        print(f"{slug}: http://localhost:{port}/  (/qq/, /ru/)", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
