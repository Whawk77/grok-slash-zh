#!/usr/bin/env python3
"""
Extract EN->ZH string literal replacements from community ui-zh vs open-source base.

Pairs -/+ lines only when, after blanking quoted strings, the line skeletons match.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
BASE = "c68e39f"
TIP = "5dc867c"
REPO = "gzy3894-png/grok-build"

STR_RE = re.compile(r'"((?:\\.|[^"\\])*)"')
PATH_PREFIXES = (
    "crates/codegen/xai-grok-pager/",
    "crates/codegen/xai-grok-pager-render/",
    "crates/codegen/xai-grok-workspace/",
    "crates/codegen/xai-grok-shell/src/session/acp_types.rs",
)

# Never remap these (command tokens / wire ids / config keys)
BLOCKLIST_EXACT = {
    "always-approve",
    "auto",
    "plan",
    "yolo",
    "quit",
    "exit",
    "help",
    "compact",
    "model",
    "settings",
    "login",
    "logout",
    "true",
    "false",
    "none",
    "default",
}


def gh_api_raw(path: str) -> bytes:
    r = subprocess.run(["gh", "api", path], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", errors="replace"))
    return r.stdout


def has_cjk(s: str) -> bool:
    return any("\u4e00" <= c <= "\u9fff" for c in s)


def skeleton(line: str) -> str:
    """Blank string contents so structure can be compared."""
    body = line[1:] if line[:1] in "+-" else line
    return STR_RE.sub('""', body)


def extract_strings(line: str) -> list[str]:
    body = line[1:] if line[:1] in "+-" else line
    return [m.group(1) for m in STR_RE.finditer(body)]


def unescape(s: str) -> str:
    try:
        return bytes(s, "utf-8").decode("unicode_escape")
    except Exception:
        return s.encode("utf-8").decode("unicode_escape", errors="replace")


def should_map(en: str, zh: str) -> bool:
    if not en or not zh or en == zh:
        return False
    if en in BLOCKLIST_EXACT or zh in BLOCKLIST_EXACT:
        return False
    if has_cjk(en):
        return False
    if not has_cjk(zh):
        # allow non-CJK zh only for pure punctuation tweaks — skip
        return False
    # skip pure format/ident
    if re.fullmatch(r"[\w\-./:]+", en) and " " not in en and len(en) < 20:
        return False
    # skip test paths
    if en.startswith("/tmp/") or en.startswith("C:\\"):
        return False
    return True


def pair_patch(patch: str) -> dict[str, str]:
    mapping: dict[str, str] = {}
    # Group into hunks; within each hunk pair by skeleton
    removed: list[str] = []
    added: list[str] = []

    def flush():
        nonlocal removed, added
        # index added by skeleton
        buckets: dict[str, list[str]] = {}
        for a in added:
            buckets.setdefault(skeleton(a), []).append(a)
        for r in removed:
            sk = skeleton(r)
            if sk not in buckets or not buckets[sk]:
                continue
            a = buckets[sk].pop(0)
            rs, as_ = extract_strings(r), extract_strings(a)
            if len(rs) != len(as_):
                # zip min still if counts differ slightly
                pass
            for en, zh in zip(rs, as_):
                # keep raw escaped form as in source for exact replace
                if should_map(en, zh):
                    mapping[en] = zh
        removed, added = [], []

    for line in patch.splitlines():
        if line.startswith("@@"):
            flush()
            continue
        if line.startswith("---") or line.startswith("+++"):
            continue
        if line.startswith("-"):
            removed.append(line)
        elif line.startswith("+"):
            added.append(line)
    flush()
    return mapping


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    print("Fetching compare...", flush=True)
    cache = OUT / "_compare_ui_zh.json"
    if cache.exists() and cache.stat().st_size > 1000:
        raw = cache.read_bytes()
        print(f"using cache {cache} ({len(raw)} bytes)", flush=True)
    else:
        raw = gh_api_raw(f"repos/{REPO}/compare/{BASE}...{TIP}")
        cache.write_bytes(raw)
    data = json.loads(raw.decode("utf-8"))
    files = data.get("files") or []
    print(f"files in compare: {len(files)}", flush=True)

    all_map: dict[str, str] = {}
    per_file: dict[str, int] = {}

    for f in files:
        path = f["filename"]
        if not any(path.startswith(p) or path == p for p in PATH_PREFIXES):
            continue
        patch = f.get("patch")
        if not patch:
            # large file — fetch both blobs and line-diff ourselves
            continue
        m = pair_patch(patch)
        if m:
            per_file[path] = len(m)
            for k, v in m.items():
                if k not in all_map:
                    all_map[k] = v
                elif all_map[k] != v and has_cjk(v):
                    all_map[k] = v

    # Files with truncated/missing patches: pull both sides
    import base64

    def get_file(ref: str, path: str) -> str | None:
        r = subprocess.run(
            ["gh", "api", f"repos/{REPO}/contents/{path}?ref={ref}"],
            capture_output=True,
        )
        if r.returncode != 0:
            return None
        return base64.b64decode(json.loads(r.stdout)["content"]).decode("utf-8")

    for f in files:
        path = f["filename"]
        if not any(path.startswith(p) or path == p for p in PATH_PREFIXES):
            continue
        if f.get("patch") and path in per_file:
            continue
        if f.get("status") == "added":
            continue
        print(f"full-file pair: {path}", flush=True)
        old = get_file(BASE, path)
        new = get_file(TIP, path)
        if not old or not new:
            continue
        # Build synthetic patch pairs via skeleton on all lines
        from collections import defaultdict

        new_buckets: dict[str, list[str]] = defaultdict(list)
        for line in new.splitlines():
            if '"' in line:
                new_buckets[skeleton("+" + line)].append("+" + line)
        file_map: dict[str, str] = {}
        for line in old.splitlines():
            if '"' not in line:
                continue
            sk = skeleton("-" + line)
            if not new_buckets.get(sk):
                continue
            a = new_buckets[sk].pop(0)
            for en, zh in zip(extract_strings("-" + line), extract_strings(a)):
                if should_map(en, zh):
                    file_map[en] = zh
                    all_map.setdefault(en, zh)
        if file_map:
            per_file[path] = per_file.get(path, 0) + len(file_map)

    out = {
        "source": f"{REPO} {BASE}...{TIP}",
        "description_count": len(all_map),
        "file_count": len(per_file),
        "descriptions": dict(sorted(all_map.items(), key=lambda kv: (-len(kv[0]), kv[0]))),
        "by_file": dict(sorted(per_file.items())),
    }
    (OUT / "community_ui_map.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"mapped strings: {len(all_map)} from {len(per_file)} files", flush=True)
    for i, (k, v) in enumerate(list(all_map.items())[:20]):
        print(f"  {k!r} -> {v!r}", flush=True)
    # sanity checks
    bad = [k for k, v in all_map.items() if k.startswith("Format:") and "路径" in v]
    print(f"sanity bad Format pairs: {len(bad)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
