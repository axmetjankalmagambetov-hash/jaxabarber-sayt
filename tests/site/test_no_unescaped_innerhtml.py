"""Lint-style check: every ${...} inside an innerHTML template in app.js is escaped (escapeHtml(...), which also wraps
u(...) for links and images), a fixed constant (icons, class names chosen from string literals), or a condition
whose branches are literals. Data reaching the page any other way would be an XSS hole once admins type data."""
import re
from pathlib import Path

APP_JS = Path(__file__).resolve().parents[2] / "web" / "obsidian-ice-design" / "js" / "app.js"
ALLOWED_NAMES = {"cardCls", "avaCls", "badgeCls", "thumbs"}
ALLOWED_PREFIXES = ("escapeHtml(", "WHY_ICONS[", "DELIVERY_ICONS[")
LITERAL = re.compile(r"""^(''|""|'[^'$]*'|`[\s\S]*`)$""")


def _skip_string(src: str, i: int) -> int:
    quote = src[i]
    i += 1
    while src[i] != quote:
        i += 2 if src[i] == "\\" else 1
    return i + 1


def _template(src: str, i: int, found: list[str]) -> int:
    """src[i] == '`'. Returns the index after the closing backtick; appends every ${...} expression to found."""
    i += 1
    while src[i] != "`":
        if src[i] == "\\":
            i += 2
        elif src.startswith("${", i):
            start = i + 2
            i = _code(src, start, found, until="}")
            found.append(src[start:i].strip())
            i += 1
        else:
            i += 1
    return i + 1


def _code(src: str, i: int, found: list[str], until: str) -> int:
    """Walk JS code from i to the first `until` char at depth 0 (outside strings and templates)."""
    depth = 0
    while True:
        ch = src[i]
        if ch in "'\"":
            i = _skip_string(src, i)
        elif ch == "`":
            i = _template(src, i, found)
        elif ch in "([{":
            depth += 1
            i += 1
        elif ch in ")]}" and depth > 0:
            depth -= 1
            i += 1
        elif ch == until and depth == 0:
            return i
        else:
            i += 1


def _ternary_branches(expr: str) -> list[str] | None:
    """'cond ? A : B' -> [A, B] when A and B are split at depth 0; else None."""
    depth, q, parts, start, mode = 0, None, [], 0, "cond"
    i = 0
    while i < len(expr):
        ch = expr[i]
        if q:
            if ch == "\\":
                i += 1
            elif ch == q:
                q = None
        elif ch in "'\"`":
            q = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif depth == 0 and ch == "?" and mode == "cond":
            start, mode = i + 1, "a"
        elif depth == 0 and ch == ":" and mode == "a":
            parts.append(expr[start:i].strip())
            start, mode = i + 1, "b"
        i += 1
    if mode != "b":
        return None
    parts.append(expr[start:].strip())
    return parts


def _allowed(expr: str) -> bool:
    if expr in ALLOWED_NAMES or expr.startswith(ALLOWED_PREFIXES):
        return True
    branches = _ternary_branches(expr)
    return bool(branches) and all(LITERAL.match(b) for b in branches)


def innerhtml_expressions(src: str) -> list[str]:
    found: list[str] = []
    for match in re.finditer(r"\.innerHTML\s*=(?!=)", src):
        _code(src, match.end(), found, until=";")
    return found


def test_every_innerhtml_value_is_escaped():
    src = APP_JS.read_text(encoding="utf-8")
    exprs = innerhtml_expressions(src)
    assert len(exprs) > 50  # the scanner really looked inside the templates
    bad = [e for e in exprs if not _allowed(e)]
    assert bad == []


def test_scanner_catches_a_raw_value():
    src = "el.innerHTML = `<b>${escapeHtml(a)}</b><img src=\"${p.image}\">${x ? `<i>${y}</i>` : ''}`;"
    exprs = innerhtml_expressions(src)
    assert [e for e in exprs if not _allowed(e)] == ["p.image", "y"]


def test_account_and_reviews_build_with_text_only():
    """Stage 6A files build every element with textContent; the one innerHTML is a fixed icon constant."""
    js_dir = APP_JS.parent
    for name in ("account.js", "reviews.js"):
        src = (js_dir / name).read_text(encoding="utf-8")
        uses = re.findall(r"\.innerHTML\s*=\s*([^;]+);", src)
        assert all(u.split("//")[0].strip() == "TG_ICON" for u in uses), (name, uses)
        assert "insertAdjacentHTML" not in src and "outerHTML" not in src
