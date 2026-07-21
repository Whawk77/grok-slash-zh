# Grok Build 斜杠菜单汉化（slash-zh）

只汉化 **`/` 斜杠指令下拉菜单里的说明文字（description）**，**不改**命令名（`/compact`、`/help` 等仍为英文），也**不改**其它 TUI 界面。

上游：[xai-org/grok-build](https://github.com/xai-org/grok-build)（Apache-2.0）

## 效果

输入 `/` 后，菜单类似：

| 命令（保持英文） | 说明（中文） |
|------------------|--------------|
| `/compact` | 压缩对话历史 |
| `/model` | 切换当前模型 |
| `/help` | 浏览命令与键盘快捷键 |

## 构建（GitHub Actions，无需本机 Rust）

1. 打开本仓库 **Actions** → **Build Windows slash-zh** → **Run workflow**
2. `upstream_ref` 默认 `main`（跟踪官方最新）；也可钉某个 commit
3. 等待约 40–90 分钟（Windows 全量编译）
4. 下载 artifact：`grok-slash-zh-windows-amd64-<shortsha>`
5. 内含 `grok-app.exe` / `xai-grok-pager.exe`

## 安装（请先备份）

官方安装路径常见为：

```text
%USERPROFILE%\.grok\bin\grok.exe
```

或 portable 的 `grok-app.exe`。

```powershell
# 备份
Copy-Item $env:USERPROFILE\.grok\bin\grok.exe $env:USERPROFILE\.grok\bin\grok.exe.bak-en

# 替换（按你实际下载路径修改）
Copy-Item .\grok-app.exe $env:USERPROFILE\.grok\bin\grok.exe -Force

# 校验
Get-FileHash $env:USERPROFILE\.grok\bin\grok.exe -Algorithm SHA256
```

回滚：把 `.bak-en` 拷回即可。

> 注意：此二进制是**社区编译**的上游源码 + 文案补丁，**非 xAI 官方签名渠道**。登录/会话/技能逻辑与上游一致，仅菜单说明为中文。

## 本地只改源码（不编译）

```powershell
# 已有 grok-build 克隆时：
python apply_translations.py --root D:\path\to\grok-build --map translations.json
```

## 仓库文件

| 文件 | 作用 |
|------|------|
| `translations.json` | 英文 description / placeholder → 中文 |
| `apply_translations.py` | 对上游 `slash/commands/*.rs` 做精确字符串替换 |
| `extract_slash_desc.py` | 从官方 + 社区 ui-zh 拉取对照（维护用） |
| `build_translations.py` | 生成 `translations.json` |
| `.github/workflows/build-windows.yml` | 拉上游 → 打补丁 → Windows release 构建 |

## 与全量汉化的区别

| | 本仓库 slash-zh | [gzy3894-png/grok-cli-zh](https://github.com/gzy3894-png/grok-cli-zh) |
|--|-----------------|----------------------------------------------------------------------|
| 范围 | 仅斜杠菜单说明 | 整 UI 中文 |
| 上游跟踪 | CI 可选 `main` 最新 | 停在较早 tip |
| 命令名 | 英文 | 英文 |

## License

- 上游 Grok Build：Apache-2.0
- 本仓库的译文表与脚本：Apache-2.0
