#!/usr/bin/env python3
"""Build final en->zh maps for slash menu strings (description + common placeholders)."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Manual fills for official-only / multi-branch strings (not in community map).
EXTRA_DESC = {
    "Jump to a turn in the conversation": "跳转到对话中的某一回合",
    "Run a prompt on a recurring interval": "按间隔循环执行提示词",
    "Toggle multiline input mode (swap Enter and Shift+Enter)": "切换多行输入（交换 Enter 与 Shift+Enter）",
    "Toggle the timeline sidebar": "切换时间线侧栏",
    "Save a memory note": "保存一条记忆",
    "Hidden easter egg": "隐藏彩蛋",
    "Toggle the scroll-diagnostics HUD": "切换滚动诊断 HUD",
    "Reopen this session in minimal (scrollback-native) mode — switch back with /fullscreen": "在精简模式（终端回滚）重新打开本会话 — 用 /fullscreen 切回",
    "Reopen this session in fullscreen mode — switch back with /minimal": "在全屏模式重新打开本会话 — 用 /minimal 切回",
    "Dictation (Ctrl+Space/F8; Esc/Enter to stop)": "语音听写（Ctrl+Space/F8；Esc/Enter 结束）",
    "Toggle dictation (Ctrl+Space/F8; Esc/Enter to stop)": "切换语音听写（Ctrl+Space/F8；Esc/Enter 结束）",
}

EXTRA_PLACEHOLDER = {
    "compaction instructions": "压缩说明",
    "[context]": "[上下文]",
    "[N] [file]": "[N] [文件]",
    "[N]": "[N]",
    "path": "路径",
    "hide|show": "hide|show",
    "<question>": "<问题>",
    "[memory note text]": "[记忆内容]",
    "[interval] <prompt>": "[间隔] <提示词>",
    "model name": "模型名",
    "name": "名称",
    "theme name": "主题名",
}


def main() -> None:
    rows = json.loads((ROOT / "slash-descriptions.json").read_text(encoding="utf-8"))
    desc: dict[str, str] = dict(EXTRA_DESC)
    ph: dict[str, str] = dict(EXTRA_PLACEHOLDER)

    for r in rows:
        en = (r.get("en") or "").strip()
        zh = (r.get("zh_community") or "").strip()
        if en and zh:
            desc[en] = zh
        en_ph = (r.get("en_placeholder") or "").strip()
        zh_ph = (r.get("zh_community_placeholder") or "").strip()
        if en_ph and zh_ph:
            ph[en_ph] = zh_ph
        elif en_ph and en_ph in EXTRA_PLACEHOLDER:
            ph[en_ph] = EXTRA_PLACEHOLDER[en_ph]

    # Prefer community copy when both exist
    for r in rows:
        en = (r.get("en") or "").strip()
        zh = (r.get("zh_community") or "").strip()
        if en and zh:
            desc[en] = zh

    missing = []
    for r in rows:
        en = (r.get("en") or "").strip()
        if en and en not in desc:
            missing.append(en)

    out = {
        "version": 1,
        "scope": "slash_menu_descriptions_and_placeholders",
        "note": "Only replace exact string literals in slash/commands/*.rs. Keep /command names English.",
        "descriptions": desc,
        "placeholders": ph,
        "missing_from_source_scan": missing,
    }
    (ROOT / "translations.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"descriptions: {len(desc)}")
    print(f"placeholders: {len(ph)}")
    print(f"missing: {missing}")


if __name__ == "__main__":
    main()
