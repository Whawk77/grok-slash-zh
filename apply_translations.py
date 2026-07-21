#!/usr/bin/env python3
"""
Apply slash-menu Chinese translations to a grok-build source tree.

Only rewrites exact string literals under:
  crates/codegen/xai-grok-pager/src/slash/commands/

Command names (/compact, /help, ...) stay English.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def replace_literals(text: str, mapping: dict[str, str]) -> tuple[str, int]:
    """Replace "EN" with "ZH" for exact map keys (longest first)."""
    count = 0
    # Longest first to avoid partial overlaps
    for en in sorted(mapping.keys(), key=len, reverse=True):
        zh = mapping[en]
        if not en or en == zh:
            continue
        needle = f'"{en}"'
        repl = f'"{zh}"'
        n = text.count(needle)
        if n:
            text = text.replace(needle, repl)
            count += n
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
    cargo_toml.write_text(raw.rstrip() + block + "\n", encoding="utf-8")
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--root",
        type=Path,
        required=True,
        help="Path to grok-build checkout root",
    )
    ap.add_argument(
        "--map",
        type=Path,
        default=Path(__file__).with_name("translations.json"),
    )
    args = ap.parse_args()
    root: Path = args.root
    data = json.loads(args.map.read_text(encoding="utf-8"))
    mapping: dict[str, str] = {}
    mapping.update(data.get("placeholders") or {})
    mapping.update(data.get("descriptions") or {})

    cmd_dir = root / "crates/codegen/xai-grok-pager/src/slash/commands"
    if not cmd_dir.is_dir():
        print(f"ERROR: missing {cmd_dir}", file=sys.stderr)
        return 1

    total = 0
    files_touched = 0
    for path in sorted(cmd_dir.rglob("*.rs")):
        text = path.read_text(encoding="utf-8")
        new, n = replace_literals(text, mapping)
        if n:
            path.write_text(new, encoding="utf-8")
            files_touched += 1
            total += n
            print(f"  {path.relative_to(root)}: {n} replacement(s)")

    cargo = root / "Cargo.toml"
    if cargo.is_file() and ensure_release_win(cargo):
        print("  Cargo.toml: added [profile.release-win]")

    print(f"Done: {total} string replacements in {files_touched} files")
    if total == 0:
        print("WARNING: zero replacements — map may be stale vs this source tip")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
