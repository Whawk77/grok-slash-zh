#!/usr/bin/env python3
"""Merge community, slash, and current-upstream overlays."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    community = json.loads((ROOT / "community_ui_map.json").read_text(encoding="utf-8"))
    slash = json.loads((ROOT / "translations.json").read_text(encoding="utf-8"))
    current = json.loads((ROOT / "translations_current.json").read_text(encoding="utf-8"))

    desc: dict[str, str] = {}
    # community first
    for k, v in (community.get("descriptions") or {}).items():
        if "/tmp/" in k or "\\\\" in k:
            continue
        desc[k] = v
    # slash map overlays (more curated)
    for k, v in (slash.get("descriptions") or {}).items():
        desc[k] = v
    for k, v in (slash.get("placeholders") or {}).items():
        desc[k] = v
    # Current-upstream manual copy wins over both older sources.
    for k, v in (current.get("descriptions") or {}).items():
        desc[k] = v

    out = {
        "version": 2,
        "scope": "full_ui_zh_keep_command_tokens_en",
        "note": (
            "Replace exact UI string literals with Chinese. "
            "Keep slash command names, config wire ids, and canonical mode keys in English."
        ),
        "source": {
            "community": community.get("source"),
            "slash_overlay": "translations.json",
            "current_overlay": current.get("upstream_baseline"),
        },
        "descriptions": dict(
            sorted(desc.items(), key=lambda kv: (-len(kv[0]), kv[0]))
        ),
        "count": len(desc),
    }
    path = ROOT / "translations_ui.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path} count={len(desc)}")


if __name__ == "__main__":
    main()
