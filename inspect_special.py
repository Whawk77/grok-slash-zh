#!/usr/bin/env python3
import base64
import json
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
files = [
    "effort_levels.rs",
    "gboom.rs",
    "remember.rs",
    "screen_mode_switch.rs",
    "scroll_debug.rs",
    "voice.rs",
    "jump.rs",
    "loop_cmd.rs",
]
for f in files:
    path = f"crates/codegen/xai-grok-pager/src/slash/commands/{f}"
    r = subprocess.run(
        ["gh", "api", f"repos/xai-org/grok-build/contents/{path}"],
        capture_output=True,
    )
    if r.returncode != 0:
        print("FAIL", f, r.stderr.decode("utf-8", errors="replace")[:200])
        continue
    t = base64.b64decode(json.loads(r.stdout)["content"]).decode("utf-8")
    print("====", f, "====")
    lines = t.splitlines()
    for i, l in enumerate(lines):
        key = any(
            k in l
            for k in (
                "fn description",
                "fn name",
                "fn aliases",
                "arg_placeholder",
                'return "',
            )
        )
        if key or (i > 0 and "fn description" in lines[i - 1]):
            for j in range(max(0, i - 1), min(len(lines), i + 8)):
                print(f"{j + 1}: {lines[j]}")
            print("---")
