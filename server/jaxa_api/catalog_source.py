"""Read the site's catalog.js as Python data (through node). Used by the seed script and the golden test."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "export_catalog.mjs"


def export_catalog_js() -> dict[str, Any]:
    node = shutil.which("node")
    if node is None:
        raise RuntimeError("node is not installed: it is needed to read web/obsidian-ice-design/data/catalog.js")
    result = subprocess.run([node, str(SCRIPT)], capture_output=True, check=True, timeout=60)
    return json.loads(result.stdout.decode("utf-8"))
