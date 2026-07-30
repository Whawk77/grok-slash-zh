#!/usr/bin/env python3
"""
Apply Chinese UI string literals to a grok-build source tree.

Default map: translations_ui.json (full UI). Falls back to translations.json.

Scope (path prefixes only):
  - xai-grok-pager (TUI)
  - xai-grok-pager-render
  - xai-grok-workspace permission prompts
  - acp_types category labels

Does NOT rename slash command tokens (/compact stays /compact).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEFAULT_GLOBS = [
    "crates/codegen/xai-grok-pager/src/**/*.rs",
    "crates/codegen/xai-grok-pager-render/src/**/*.rs",
    "crates/codegen/xai-grok-workspace/src/permission/**/*.rs",
    "crates/codegen/xai-grok-shell/src/session/acp_types.rs",
]

# Skip test code to avoid brittle English asserts (optional include via flag)
SKIP_PARTS = (
    "/tests/",
    "\\tests\\",
    "_tests.rs",
    "_test.rs",
    "/test_",
    "\\test_",
)

RUST_STRING_RE = re.compile(r'"(?:\\(?:\r?\n[ \t]*|.)|[^"\\])*"', re.DOTALL)


def _format_placeholders(s: str) -> set[str]:
    # Ignore Rust unicode escapes \u{....}
    s = re.sub(r"\\u\{[0-9a-fA-F]+\}", "", s)
    out: set[str] = set()
    i = 0
    while i < len(s):
        if s[i] == "{":
            if i + 1 < len(s) and s[i + 1] == "{":
                i += 2
                continue
            j = s.find("}", i + 1)
            if j < 0:
                break
            name = s[i + 1 : j].split(":")[0].strip()
            if re.fullmatch(r"[0-9a-fA-F]{2,6}", name or ""):
                i = j + 1
                continue
            out.add(name if name else "{}")
            i = j + 1
        else:
            i += 1
    return out


def _logical_literal(s: str) -> str:
    """Normalize Rust continuation and literal newlines for map lookup."""
    s = re.sub(r"\\\r?\n[ \t]*", "", s)
    return s.replace("\r\n", r"\n").replace("\n", r"\n").replace("\r", r"\r")


def _rust_literal_content(s: str) -> str:
    """Keep generated Rust literals single-line and source-stable."""
    return s.replace("\r\n", r"\n").replace("\n", r"\n").replace("\r", r"\r")


def replace_literals(text: str, mapping: dict[str, str]) -> tuple[str, int]:
    count = 0
    skipped = 0
    safe: dict[str, str] = {}
    for en, zh in mapping.items():
        if not en or en == zh:
            continue
        # Refuse replacements that change format!/write! placeholder sets
        # (e.g. introducing {SEP} when no SEP is in scope).
        if _format_placeholders(en) != _format_placeholders(zh):
            skipped += 1
            continue
        if "{SEP}" in zh and "{SEP}" not in en:
            skipped += 1
            continue
        logical = _logical_literal(en)
        previous = safe.get(logical)
        if previous is not None and previous != zh:
            skipped += 1
            continue
        safe[logical] = zh

    def replace(match: re.Match[str]) -> str:
        nonlocal count
        raw = match.group(0)[1:-1]
        zh = safe.get(_logical_literal(raw))
        if zh is None:
            return match.group(0)
        count += 1
        return f'"{_rust_literal_content(zh)}"'

    text = RUST_STRING_RE.sub(replace, text)
    if skipped:
        print(f"  (skipped {skipped} unsafe format mappings)")
    return text, count


def ensure_release_win(cargo_toml: Path) -> bool:
    raw = cargo_toml.read_text(encoding="utf-8")
    if "[profile.release-win]" in raw:
        return False
    block = """

# Windows CI: avoid MSVC LNK4319 PDB public-symbol limit on full pager binary.
[profile.release-win]
inherits = "release"
lto = false
codegen-units = 16
debug = 0
strip = "symbols"
"""
    cargo_toml.write_text(raw.rstrip() + block.rstrip() + "\n", encoding="utf-8")
    return True


def iter_targets(root: Path, include_tests: bool) -> list[Path]:
    files: list[Path] = []
    for pattern in DEFAULT_GLOBS:
        files.extend(root.glob(pattern))
    out = []
    for p in files:
        if not p.is_file():
            continue
        s = str(p)
        if not include_tests and p.name == "tests.rs":
            continue
        if not include_tests and any(x in s for x in SKIP_PARTS):
            continue
        out.append(p)
    return sorted(set(out))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument(
        "--map",
        type=Path,
        default=None,
        help="translations_ui.json (preferred) or translations.json",
    )
    ap.add_argument("--include-tests", action="store_true")
    args = ap.parse_args()
    root: Path = args.root

    map_path = args.map
    if map_path is None:
        cand = Path(__file__).with_name("translations_ui.json")
        map_path = cand if cand.exists() else Path(__file__).with_name("translations.json")

    data = json.loads(map_path.read_text(encoding="utf-8"))
    mapping: dict[str, str] = dict(data.get("descriptions") or {})
    # optional nested placeholders (slash map format)
    mapping.update(data.get("placeholders") or {})

    if not mapping:
        print("ERROR: empty mapping", file=sys.stderr)
        return 1

    total = 0
    files_touched = 0
    for path in iter_targets(root, args.include_tests):
        text = path.read_text(encoding="utf-8")
        new, n = replace_literals(text, mapping)
        if n:
            path.write_text(new, encoding="utf-8")
            files_touched += 1
            total += n
            print(f"  {path.relative_to(root)}: {n}")

    cargo = root / "Cargo.toml"
    if cargo.is_file() and ensure_release_win(cargo):
        print("  Cargo.toml: added [profile.release-win]")

    print(f"Done: {total} replacements in {files_touched} files (map={map_path.name})")
    if total == 0:
        print("WARNING: zero replacements", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
