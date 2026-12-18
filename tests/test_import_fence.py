"""The Pages entry and main.py must not import the removed stacks."""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def _name(*parts: str) -> str:
    return "".join(parts)


BANNED = (
    _name("path", "wise.", "pa", "ck"),
    _name("path", "wise.", "pa", "ckaging"),
    _name("path", "wise.", "tu", "rso", "_http"),
    _name("path", "wise.", "recruiter_", "accounts"),
    _name("path", "wise.", "recruiter_", "seeds"),
    _name("path", "wise.", "recruiter_", "auth_views"),
    _name("path", "wise.", "recruiter_", "notify"),
    _name("path", "wise.", "secr", "et_bl", "ob"),
)


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
    return found


def _banned_hits(modules: set[str]) -> set[str]:
    hits: set[str] = set()
    for name in modules:
        for banned in BANNED:
            if name == banned or name.startswith(banned + "."):
                hits.add(name)
    return hits


def test_pages_entry_and_main_do_not_import_removed_stacks():
    for rel in ("main.py", "pages/boot.py"):
        path = ROOT / rel
        assert path.is_file(), rel
        hits = _banned_hits(_imported_modules(path))
        assert hits == set(), (rel, hits)
