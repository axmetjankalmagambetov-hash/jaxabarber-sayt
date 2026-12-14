"""First-screen numbers of the site on a throttled phone (390 px, 4x CPU, "Fast 3G"), in the installed MS Edge.

Usage: .venv\\Scripts\\python tools\\measure_first_screen.py [runs]
Prints the median of: first contentful paint, `load` event, JS bytes transferred by the `load` event.
"""
import functools
import statistics
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[1] / "web" / "obsidian-ice-design"
# Chrome DevTools "Fast 3G" preset: 150 ms RTT (x3.75 latency factor), 1.6 Mbit/s down, 750 kbit/s up.
FAST_3G = {"offline": False, "latency": 562.5, "downloadThroughput": 1.6 * 1024 * 1024 / 8 * 0.9,
           "uploadThroughput": 750 * 1024 / 8 * 0.9}

_MARK = "window.addEventListener('load', () => { window.__loadAt = performance.now(); });"
_STATS = """() => {
  const fcp = performance.getEntriesByName('first-contentful-paint')[0];
  const js = performance.getEntriesByType('resource')
    .filter(e => e.startTime <= window.__loadAt && /\\.m?js(\\?|$)/.test(e.name))
    .reduce((s, e) => s + (e.transferSize || e.encodedBodySize || 0), 0);
  return { fcp: fcp ? fcp.startTime : null, load: window.__loadAt, js };
}"""


class _Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class _Server(ThreadingHTTPServer):
    def handle_error(self, request, client_address):  # aborted transfers when a context closes
        pass


def measure(runs=3):
    server = _Server(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(SITE)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    results = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge")
        for _ in range(runs):
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                      device_scale_factor=3)
            ctx.add_init_script(_MARK)
            page = ctx.new_page()
            cdp = ctx.new_cdp_session(page)
            cdp.send("Network.enable")
            cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
            cdp.send("Network.emulateNetworkConditions", FAST_3G)
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            page.goto(url, wait_until="load", timeout=180_000)
            results.append(page.evaluate(_STATS))
            ctx.close()
        browser.close()
    server.shutdown()
    med = {k: statistics.median(r[k] for r in results) for k in ("fcp", "load", "js")}
    print(f"runs={runs}  FCP={med['fcp'] / 1000:.2f} s  load={med['load'] / 1000:.2f} s  "
          f"JS by load={med['js'] / 1024:.0f} KB")
    return med


if __name__ == "__main__":
    measure(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
