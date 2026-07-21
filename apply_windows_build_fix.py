#!/usr/bin/env python3
"""
Patch upstream grok-build so protoc deps work on Windows CI.

Official uses --dependency_out=/dev/stdout which does not exist on Windows.
Port the gzy3894-png ui-zh approach: temp files + makefile dep parsing.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Surgical replacement: old block (official) -> new block (Windows-safe)
OLD = '''        // Can only process one input file when using --dependency_out=FILE.
        for proto in protos {
            let mut command = Command::new(protoc.unwrap_or(Path::new("protoc")));
            command
                .arg("--dependency_out=/dev/stdout")
                .arg("--descriptor_set_out=/dev/null");

            // Add protoc's well-known types include directory first (if found).
            // This is needed for Bazel sandboxed builds where protoc and its
            // include files are in different locations.
'''

NEW = '''        // Can only process one input file when using --dependency_out=FILE.
        // Unix streams deps via /dev/stdout and discards descriptors via
        // /dev/null. Windows has neither, so use temp files and parse the
        // makefile-style `target: deps` line generically.
        for proto in protos {
            let mut command = Command::new(protoc.unwrap_or(Path::new("protoc")));

            let stamp = format!(
                "{}-{}",
                std::process::id(),
                std::time::SystemTime::now()
                    .duration_since(std::time::UNIX_EPOCH)
                    .map(|d| d.as_nanos())
                    .unwrap_or(0)
            );

            let (dep_tmp, desc_tmp) = if cfg!(windows) {
                let dep = env::temp_dir().join(format!("xai-protoc-deps-{stamp}.d"));
                let desc = env::temp_dir().join(format!("xai-protoc-desc-{stamp}.pb"));
                command.arg(format!(
                    "--dependency_out={}",
                    dep.to_str().context("dep path not UTF-8")?
                ));
                command.arg(format!(
                    "--descriptor_set_out={}",
                    desc.to_str().context("desc path not UTF-8")?
                ));
                (Some(dep), Some(desc))
            } else {
                command.arg("--dependency_out=/dev/stdout");
                command.arg("--descriptor_set_out=/dev/null");
                (None, None)
            };

            // Add protoc's well-known types include directory first (if found).
            // This is needed for Bazel sandboxed builds where protoc and its
            // include files are in different locations.
'''

OLD2 = '''            let output = command.output().context("protoc command failed")?;
            if !output.status.success() {
                return Err(anyhow::anyhow!("protoc command failed"));
            }

            let output =
                String::from_utf8(output.stdout).context("protoc command output not UTF-8")?;

            let mut lines = output.lines();
            let first_line = lines.next().context("protoc command output is empty")?;
            let prefix = "/dev/null:";
            let rem = first_line.strip_prefix(prefix).with_context(|| {
                format!("protoc command output must start with /dev/null: {output:?}")
            })?;
            for line in iter::once(rem).chain(lines) {
                let line = line.trim();
                let line = line.strip_suffix("\\\\").unwrap_or(line);
                // Depending on absolute paths like
                // /Users/user/homebrew/Cellar/protobuf/29.1/include/google/protobuf/timestamp.proto
                // is valid, but we want to have output more deterministic.
                if line.contains("/include/google/protobuf/") {
                    continue;
                }
'''

# Note: in source it's strip_suffix("\\") not double-escaped in file - fix below
OLD2_REAL = r'''            let output = command.output().context("protoc command failed")?;
            if !output.status.success() {
                return Err(anyhow::anyhow!("protoc command failed"));
            }

            let output =
                String::from_utf8(output.stdout).context("protoc command output not UTF-8")?;

            let mut lines = output.lines();
            let first_line = lines.next().context("protoc command output is empty")?;
            let prefix = "/dev/null:";
            let rem = first_line.strip_prefix(prefix).with_context(|| {
                format!("protoc command output must start with /dev/null: {output:?}")
            })?;
            for line in iter::once(rem).chain(lines) {
                let line = line.trim();
                let line = line.strip_suffix("\\").unwrap_or(line);
                // Depending on absolute paths like
                // /Users/user/homebrew/Cellar/protobuf/29.1/include/google/protobuf/timestamp.proto
                // is valid, but we want to have output more deterministic.
                if line.contains("/include/google/protobuf/") {
                    continue;
                }
'''

NEW2 = r'''            let output = command.output().context("protoc command failed")?;
            if !output.status.success() {
                if let Some(p) = &dep_tmp {
                    let _ = fs::remove_file(p);
                }
                if let Some(p) = &desc_tmp {
                    let _ = fs::remove_file(p);
                }
                return Err(anyhow::anyhow!("protoc command failed"));
            }

            let dep_text = if let Some(dep_path) = &dep_tmp {
                let text = fs::read_to_string(dep_path)
                    .with_context(|| format!("read protoc deps {}", dep_path.display()))?;
                let _ = fs::remove_file(dep_path);
                text
            } else {
                String::from_utf8(output.stdout).context("protoc command output not UTF-8")?
            };
            if let Some(p) = &desc_tmp {
                let _ = fs::remove_file(p);
            }

            let mut lines = dep_text.lines();
            let first_line = lines.next().context("protoc command output is empty")?;
            // Makefile deps: `target: dep1 dep2 \`. Prefer ": " so Windows
            // drive letters in the target path (e.g. `C:\...pb:`) do not
            // split early. Fall back to the legacy `/dev/null:` prefix.
            let rem = first_line
                .split_once(": ")
                .map(|(_, r)| r)
                .or_else(|| first_line.strip_prefix("/dev/null:"))
                .with_context(|| {
                    format!("protoc dependency line missing target separator: {first_line:?}")
                })?;
            for line in iter::once(rem).chain(lines) {
                let line = line.trim();
                let line = line.strip_suffix('\\').unwrap_or(line).trim();
                // Depending on absolute paths like
                // /Users/user/homebrew/Cellar/protobuf/29.1/include/google/protobuf/timestamp.proto
                // is valid, but we want to have output more deterministic.
                if line.is_empty()
                    || line.contains("/include/google/protobuf/")
                    || line.contains("\\include\\google\\protobuf\\")
                {
                    continue;
                }
'''


def ensure_env_import(text: str) -> str:
    if "use std::env;" in text:
        return text
    # after anyhow import or first use std
    needle = "use anyhow::Context;\n"
    if needle in text:
        return text.replace(needle, needle + "use std::env;\n", 1)
    return "use std::env;\n" + text


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    args = ap.parse_args()
    path = args.root / "crates/build/xai-proto-build/src/lib.rs"
    if not path.is_file():
        print(f"ERROR: missing {path}", file=sys.stderr)
        return 1
    text = path.read_text(encoding="utf-8")
    if "cfg!(windows)" in text and "xai-protoc-deps-" in text:
        print("already patched")
        return 0
    if OLD not in text:
        print("ERROR: expected protoc block not found (upstream changed)", file=sys.stderr)
        # show a hint
        if "--dependency_out=/dev/stdout" in text:
            print("file still has /dev/stdout but surrounding text differs", file=sys.stderr)
        return 1
    if OLD2_REAL not in text:
        print("ERROR: expected dep-parse block not found", file=sys.stderr)
        return 1
    text = text.replace(OLD, NEW, 1)
    text = text.replace(OLD2_REAL, NEW2, 1)
    text = ensure_env_import(text)
    path.write_text(text, encoding="utf-8")
    print(f"patched {path.relative_to(args.root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
