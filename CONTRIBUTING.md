# 参与拾信

先阅读 [LICENSE](LICENSE)。提交前请确认你有权按项目采用的 MITNC-1.0 条款提供这些改动。讨论、文档、测试与代码都欢迎。

## 第一次运行测试

在 Windows x64 的 PowerShell 中进入项目根目录。请使用 CPython 3.11–3.13。

```powershell
.\setup.cmd
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: --require-hashes -r requirements-dev.txt
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\check.ps1
```

最后一行的执行策略只对该进程生效。请先检查脚本内容并遵守本机策略。检查包括 Python 依赖、Ruff、PowerShell 语法、离屏 Qt 测试和多档缩放。Git 工作区还会检查索引中即将提交的文件。无需登录 QQ 或 Dot。

## 做一次改动

1. 建一个短分支。一个 PR 聚焦一个问题，说明当前行为、期望行为和复现步骤。
2. 用虚构的会话名与文本写一个能复现问题的测试，避免使用聊天导出、真实截图或本机文件路径。界面改动请提供展开、禁用或小窗口等相关状态。
3. 运行检查。格式化可用 `.\.venv\Scripts\python.exe -m ruff format desktop tests scripts`。如改动接收范围、Dot 字段或保留期，同步修改 [维护说明](docs/maintenance.md) 和更新日志。
4. 精确暂存要提交的文件，执行 `git diff --cached --check` 和 `git diff --cached`。逐张打开图片核对脱敏，再运行一次检查脚本。自动检查只能识别部分风险。
5. 提交 PR 时写明验证了哪些场景，哪些仍需 Windows 实机确认。

## 适合开始的方向

- 在 `tests/test_preview.py` 增加标点、链接、数字结尾、多段提及等边界样例。
- 在 `tests/test_planner.py` 添加容易误报的中文时间表达式。
- 验证长昵称、键盘操作和高 DPI 显示。所有试验用临时目录和虚构数据。

请不要为了补收消息加入自动点击会话、未经确认的全量采集或后台联网。涉及隐私边界的设计变更，请先讨论使用场景。安全问题见 [SECURITY.md](SECURITY.md)。
