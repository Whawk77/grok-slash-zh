#!/usr/bin/env python3
import base64
import json
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
m = json.load(
    open(
        r"D:\work\AI\project\L1-grok\tools\grok-slash-zh\translations_ui.json",
        encoding="utf-8",
    )
)["descriptions"]
files = [
    "crates/codegen/xai-grok-pager/src/actions/defaults.rs",
    "crates/codegen/xai-grok-pager/src/views/turn_status.rs",
    "crates/codegen/xai-grok-pager/src/settings/defs.rs",
    "crates/codegen/xai-grok-pager/src/views/welcome/mod.rs",
    "crates/codegen/xai-grok-pager/src/views/permission_view.rs",
    "crates/codegen/xai-grok-workspace/src/permission/prompter.rs",
]
for path in files:
    r = subprocess.run(
        ["gh", "api", f"repos/xai-org/grok-build/contents/{path}"],
        capture_output=True,
    )
    if r.returncode != 0:
        print(path, "FAIL")
        continue
    t = base64.b64decode(json.loads(r.stdout)["content"]).decode("utf-8")
    hits = sum(t.count(f'"{en}"') for en in m)
    print(f"{path}: {hits}")
print("map size", len(m))
