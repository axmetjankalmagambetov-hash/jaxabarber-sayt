"""The clipper on phones (owner, 2026-11-14: "jerky while swiping"): an even follow, no lean against the swipe."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

STATIC = Path(__file__).resolve().parent.parent / "static"
NODE = shutil.which("node")


@pytest.mark.skipif(not NODE, reason="node is not installed")
def test_the_phone_follow_never_overshoots_and_keeps_its_speed_cap():
    script = f"""
      globalThis.self = {{}};
      require({json.dumps(str(STATIC / "clipper.js"))});
      const follow = self.NavbatClipper.follow, dt = 1 / 60, cap = 90 / 119, out = {{}};
      let x = 0, over = false, fastest = 0;
      for (let i = 0; i < 600; i++) {{ const y = follow(x, 1, dt, 0.12, cap); fastest = Math.max(fastest, (y - x) / dt); x = y; over = over || x > 1; }}
      out.step = {{ end: x, over, fastest }};
      x = 0; over = false; let lagMax = 0;
      for (let i = 0; i < 240; i++) {{ const target = Math.min(1, i / 120); x = follow(x, target, dt, 0.12, cap); over = over || x > target + 1e-9; lagMax = Math.max(lagMax, target - x); }}
      out.ramp = {{ over, lagMax }};
      x = 0.5; x = follow(x, 0.5, dt, 0.12, cap); out.still = x;
      console.log(JSON.stringify(out));
    """
    out = json.loads(subprocess.run([NODE, "-e", script], capture_output=True, text=True, check=True).stdout)
    assert out["step"]["over"] is False and abs(out["step"]["end"] - 1) < 1e-3
    assert out["step"]["fastest"] <= 90 / 119 + 1e-9          # a flick plays out at most ~90 frames a second
    assert out["ramp"]["over"] is False and out["ramp"]["lagMax"] < 0.2
    assert out["still"] == 0.5


def test_no_finger_lean_and_no_tilt_while_the_page_moves():
    touch = (STATIC / "touch.js").read_text(encoding="utf-8")
    old_way = touch[touch.index("if (legacy) {\n    doc.addEventListener(\"touchmove\""):]
    assert touch.count('"touchmove"') == 1 and old_way  # the finger lean lives only in the ?harakat=eski path
    assert "if (scrolling || touching) { return; }" in touch
    clipper = (STATIC / "clipper.js").read_text(encoding="utf-8")
    assert "t - lastScroll < 300" in clipper and "follow(current, target, dt" in clipper


def test_the_numbers_overlay_exists_only_with_its_parameter():
    motion = (STATIC / "motion.js").read_text(encoding="utf-8")
    assert 'query.get("fps") === "1"' in motion and "init.stats = !!overlay" in motion
