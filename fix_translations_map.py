#!/usr/bin/env python3
"""Sanitize translations_ui.json so replacements stay valid Rust format strings."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def format_placeholders(s: str) -> set[str]:
    """Named/implicit format placeholders used by format!/write! (approx)."""
    # Ignore Rust unicode escapes \u{....} so \u{00b7} is not a placeholder.
    s = re.sub(r"\\u\{[0-9a-fA-F]+\}", "", s)
    out = set()
    i = 0
    while i < len(s):
        if s[i] == "{":
            if i + 1 < len(s) and s[i + 1] == "{":
                i += 2
                continue
            j = s.find("}", i + 1)
            if j < 0:
                break
            inner = s[i + 1 : j]
            name = inner.split(":")[0].strip()
            # skip pure hex fragments that slipped through
            if re.fullmatch(r"[0-9a-fA-F]{2,6}", name or ""):
                i = j + 1
                continue
            out.add(name if name else "{}")
            i = j + 1
        else:
            i += 1
    return out

def sanitize_zh(en: str, zh: str) -> str | None:
    """Return fixed zh, or None to drop mapping."""
    # Never introduce {SEP} — upstream has no SEP const under string-only apply
    if "{SEP}" in zh:
        zh = zh.replace("{SEP}", " | ")
    # Drop mappings that change format placeholder set (breaks compile)
    if format_placeholders(en) != format_placeholders(zh):
        # try common safe fixes only if en placeholders preserved after SEP fix
        if format_placeholders(en) != format_placeholders(zh):
            return None
    # Reject obvious wrong mass-maps
    if en.strip() in {r" \u{00b7} {} {noun}", " \\u{00b7} {} {noun}"} or (
        "{noun}" in en and "子代理" in zh and "noun" not in zh
    ):
        return " | {} {noun}"
    return zh


def main() -> None:
    path = ROOT / "translations_ui.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    desc: dict[str, str] = dict(data["descriptions"])

    # Explicit overrides for known format strings (official main shapes)
    overrides = {
        # unicode middot as actual char
        "Auto-compact at {threshold_percent}% \u00b7 ~{} tokens remaining": "自动压缩阈值 {threshold_percent}% | 约剩 {} tokens",
        "Turns: {turn_count} \u00b7 Tool calls: {tool_call_count} \u00b7 Compactions: {compaction_count}": "回合: {turn_count} | 工具调用: {tool_call_count} | 压缩次数: {compaction_count}",
        " \u00b7 {} {noun}": " | {} {noun}",
        " \u00b7 {held_queue} queued — Enter to send now": " | {held_queue} 条排队 - Enter 立即发送",
        " \u00b7 {held_queue} queued": " | {held_queue} 条排队",
        # rust source escape form as stored in some maps
        "Auto-compact at {threshold_percent}% \\u{00b7} ~{} tokens remaining": "自动压缩阈值 {threshold_percent}% | 约剩 {} tokens",
        "Turns: {turn_count} \\u{00b7} Tool calls: {tool_call_count} \\u{00b7} Compactions: {compaction_count}": "回合: {turn_count} | 工具调用: {tool_call_count} | 压缩次数: {compaction_count}",
        " \\u{00b7} {} {noun}": " | {} {noun}",
        " · {held_queue} queued — Enter to send now": " | {held_queue} 条排队 - Enter 立即发送",
        " · {held_queue} queued": " | {held_queue} 条排队",
    }

    new_desc: dict[str, str] = {}
    dropped = []
    fixed = []
    for en, zh in desc.items():
        if en in overrides:
            new_desc[en] = overrides[en]
            if overrides[en] != zh:
                fixed.append(en)
            continue
        out = sanitize_zh(en, zh)
        if out is None:
            dropped.append((en, zh))
            continue
        if out != zh:
            fixed.append(en)
        new_desc[en] = out

    for en, zh in overrides.items():
        new_desc[en] = zh

    data["descriptions"] = dict(
        sorted(new_desc.items(), key=lambda kv: (-len(kv[0]), kv[0]))
    )
    data["count"] = len(new_desc)
    data["sanitized"] = True
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"kept {len(new_desc)} dropped {len(dropped)} fixed {len(fixed)}")
    for en, zh in dropped[:20]:
        print("DROP", repr(en)[:80], "->", repr(zh)[:80])
    # verify no SEP left
    sep_left = [k for k, v in new_desc.items() if "SEP" in k or "SEP" in v]
    print("SEP remaining", len(sep_left))
    # verify placeholder parity
    bad = []
    for en, zh in new_desc.items():
        if format_placeholders(en) != format_placeholders(zh):
            bad.append((en, zh))
    print("placeholder mismatch", len(bad))
    for en, zh in bad[:15]:
        print("BAD", format_placeholders(en), format_placeholders(zh), repr(en)[:60], repr(zh)[:60])


if __name__ == "__main__":
    main()
