#!/usr/bin/env python3
"""Extract slash command descriptions from official + community ui-zh."""
from __future__ import annotations

import base64
import json
import re
import subprocess
import sys
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
DESC_RE = re.compile(
    r"fn description\(&self\)\s*->\s*&str\s*\{\s*\n\s*\"([^\"]*)\"",
    re.M,
)
NAME_RE = re.compile(
    r"fn name\(&self\)\s*->\s*&str\s*\{\s*\n\s*\"([^\"]*)\"",
    re.M,
)
# Optional: arg_placeholder also shows in menu UX
PLACEHOLDER_RE = re.compile(
    r"fn arg_placeholder\(&self\)\s*->\s*Option<&str>\s*\{\s*\n\s*Some\(\"([^\"]*)\"\)",
    re.M,
)


def gh_json(args: list[str]):
    r = subprocess.run(["gh", "api", *args], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", errors="replace"))
    return json.loads(r.stdout.decode("utf-8"))


def gh_file(repo: str, path: str, ref: str) -> str | None:
    try:
        data = gh_json([f"repos/{repo}/contents/{path}?ref={ref}"])
    except RuntimeError:
        return None
    return base64.b64decode(data["content"]).decode("utf-8")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    tree = gh_json(["repos/xai-org/grok-build/git/trees/main?recursive=1"])
    prefix = "crates/codegen/xai-grok-pager/src/slash/commands/"
    paths = sorted(
        t["path"]
        for t in tree["tree"]
        if t["path"].startswith(prefix)
        and t["path"].endswith(".rs")
        and not t["path"].endswith("mod.rs")
    )
    print(f"files: {len(paths)}", flush=True)

    rows = []
    for p in paths:
        en_src = gh_file("xai-org/grok-build", p, "main") or ""
        zh_src = gh_file("gzy3894-png/grok-build", p, "ui-zh") or ""
        en_d = (m.group(1) if (m := DESC_RE.search(en_src)) else "")
        zh_d = (m.group(1) if (m := DESC_RE.search(zh_src)) else "")
        en_n = (m.group(1) if (m := NAME_RE.search(en_src)) else Path(p).stem)
        en_ph = (m.group(1) if (m := PLACEHOLDER_RE.search(en_src)) else "")
        zh_ph = (m.group(1) if (m := PLACEHOLDER_RE.search(zh_src)) else "")
        if zh_d == en_d:
            zh_d = ""
        if zh_ph == en_ph:
            zh_ph = ""
        row = {
            "file": Path(p).name,
            "path": p,
            "name": en_n,
            "en": en_d,
            "zh_community": zh_d,
            "en_placeholder": en_ph,
            "zh_community_placeholder": zh_ph,
        }
        rows.append(row)
        print(f"/{en_n}\t{en_d}\t{zh_d}", flush=True)

    (OUT_DIR / "slash-descriptions.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {OUT_DIR / 'slash-descriptions.json'}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
