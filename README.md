# Grok Build UI 汉化（ui-zh）

**命令 token 保持英文**（`/compact`、`/help`、`always-approve` 等），**用户可见解释全部中文**：

- 斜杠菜单说明（description）
- 快捷键 / long_help
- 设置项 label / description
- 欢迎页、仪表盘、状态栏
- 权限确认框、会话确认对话框
- 思考块 / 工具状态 / 图片预览文案
- 等 TUI 可见文案

上游：[xai-org/grok-build](https://github.com/xai-org/grok-build)（Apache-2.0）  
译文来源：社区 [gzy3894-png/grok-build `ui-zh`](https://github.com/gzy3894-png/grok-build/tree/ui-zh) 抽取 + 斜杠表补全，再应用到**当前官方 main**。

当前手工增量已对齐上游 `500129c`（2026-07-29），覆盖新版工作流、教程、诊断、隐私、语音与设置界面。构建仍默认跟随最新官方 `main`。

## 原则

| 保持英文 | 改成中文 |
|----------|----------|
| `/compact`、`/model` 等命令名 | 菜单右侧说明 |
| 配置 wire 值 `always-approve` | 权限弹窗选项文案 |
| 内部 id / 工具名 | 状态栏、提示、确认框 |

## 构建（GitHub Actions）

1. Actions → **Build Windows UI-zh** → Run workflow  
2. `upstream_ref` 默认 `main`  
3. 等待约 40–90 分钟  
4. 下载 artifact：`grok-ui-zh-windows-amd64-<sha>`  
5. 得到 `grok-app.exe`

## 安装（务必先备份）

```powershell
Copy-Item $env:USERPROFILE\.grok\bin\grok.exe $env:USERPROFILE\.grok\bin\grok.exe.bak-en
Copy-Item .\grok-app.exe $env:USERPROFILE\.grok\bin\grok.exe -Force
```

回滚：恢复 `.bak-en`。

> 社区自编译，非 xAI 官方签名渠道。

## 维护

```powershell
# 从社区 diff 重抽映射
python extract_community_map.py
python build_translations.py
python merge_ui_translations.py
python fix_translations_map.py

# 应用到本地 grok-build 源码树
python apply_translations.py --root D:\path\to\grok-build --map translations_ui.json
```

| 文件 | 作用 |
|------|------|
| `translations_ui.json` | **全量 UI** 英→中（构建用） |
| `community_ui_map.json` | 社区 ui-zh 抽取结果 |
| `translations.json` | 斜杠菜单精校层 |
| `translations_current.json` | 当前官方 main 的手工增量层 |
| `apply_translations.py` | 在上游源码中精确替换字符串 |

## 已知限制

- 官方新版本若改写英文原文，旧映射会 miss → 需重抽/补译  
- 未做运行时语言切换（硬编码中文）  
- 未完整移植社区 CJK 宽度布局补丁，个别 Windows 终端可能仍有截字  
- 单元测试文件默认不汉化（避免英文 assert 崩）

## License

上游 Apache-2.0；本仓库译文与脚本 Apache-2.0。
