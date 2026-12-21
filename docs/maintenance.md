# 维护说明

## 消息路径

| 模块 | 职责 | 重点验证 |
| --- | --- | --- |
| desktop/qq_preview.ps1 | 从 QQ 无障碍控件读取名单内预览及当前气泡 | 控件顺序、角标、重名、隐藏窗口 |
| desktop/inbox.py | Reader 管理子进程，decode 解包，Inbox 按名单过滤并对齐预览和气泡 | 空名单、首次基线、跨来源去重、暂停恢复 |
| desktop/rules.py、planner.py | 分类、时间推测、提醒策略与上下文关联 | 含糊时间、改期、群内成员限制 |
| desktop/qq_digest.py | 保留期、过滤、序列化与恢复 | 同一事件 ID、过期清理、旧版迁移 |
| desktop/receiver.py、notify.py | Qt 主线程接收队列结果，保存配置并合并系统通知 | 切换名单后丢弃过时扫描，通知不含正文 |
| desktop/design.py、meadow.py | 共享样式、像素场景和按钮 | 下拉展开状态、DPI、最小窗口尺寸 |

QQ 子进程通过标准输入接收换行分隔的名单，使用 UTF-8 再转 Base64。返回按行封包，字段用竖线分隔。name 表示名称，row 表示会话预览，bubble 表示当前会话气泡。done 结束一轮。Base64 只做编码。解析失败或没有可用窗口时不要把旧状态标为成功。

## Dot 文件契约

根目录为 `%LOCALAPPDATA%\Shixin\Preview`。文件分别以临时文件替换写入，两份之间没有跨文件事务。读取时检查 updated，跨文件按 id 去重。

- `QQ重要消息.json` 为最近 24 小时的重要消息子集。
- `Dot上下文.json` 为最近 7 天且最多 5000 条的名单内消息，也是重启时的恢复来源。
- `approved.json`、`alerts.json` 和 `.paused-context.json` 属于本机内部数据，不应授权给 Dot。

| 字段 | 含义 |
| --- | --- |
| updated | 带时区偏移的本机更新时间 |
| capture | starting 初始化，ok 全部匹配，partial 部分匹配，unavailable 不可读，paused 暂停，empty 空名单 |
| items | 按接收顺序排列。paused 和 empty 时为空 |
| id、thread、review | 本地事件 ID、连续消息组、可能相关的旧消息 ID。与 QQ 原始消息编号无关 |
| conversation、chat_type、channel | 会话名、群聊或好友、会话预览或聊天气泡 |
| sender、sender_basis、mentioned | 发言人、判断依据、可辨认的提及标记。字段可能为空或不完整 |
| text、category、received、at | 读取的文字、规则分类、带时区接收时间、本机推测时间。at 不是已设置的闹钟 |

变更字段时，先为旧文件补恢复测试。已部署的 Dot 指令不会自动升级。采集状态只说明本机可见性，不能证明消息完整或 Dot 已处理。

## 发布前

1. 在干净副本中按 [贡献指南](../CONTRIBUTING.md) 安装、运行测试，检查 Windows CI 三个 Python 版本。更新 PySide6 时同步检查 shiboken6 和 win_amd64 wheel 的 SHA-256，使用官方 PyPI 文件信息核对。
2. 用测试账号或合成数据检查空名单、重名、免打扰预览、断开恢复、托盘退出、Dot 文件刷新。不要在使用中的个人资料目录做破坏性测试。
3. 检查更新日志、许可证、截图、压缩包内容、提交作者和完整历史。确认私密漏洞报告和 main 的三项必需检查仍已启用。
4. 经维护者确认版本与发布范围后再打标签和发布。源码包用 `git archive --format=zip --prefix=Shixin/ -o ../Shixin-source.zip HEAD` 生成。不要直接压缩工作目录。

## Windows x64 打包

使用干净的 Python 3.13 x64 环境，安装 Inno Setup 6.7.4。编译器下载地址和 SHA-256 见 [Release 工作流](../.github/workflows/release.yml)。在仓库根目录执行以下命令，将 ISCC.exe 替换为本机编译器完整路径。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: --require-hashes -r requirements-dev.txt -r requirements-build.txt
.\scripts\check.ps1
.\.venv\Scripts\python.exe scripts/build.py v0.1.0 --iscc ISCC.exe
```

产物在 dist。构建会重新生成 dist/Shixin，不要将个人文件放在这个目录。更新 Qt 时同步核对 packaging 下的许可和源码链接。

## 发行流程

- 通过 PR 更新 CHANGELOG.md 和 docs/release-notes.md，等待三个 Windows 检查全部通过再合并。单人维护时无需额外批准。
- 在 Actions 手动运行 Release 会以 v0.0.0 演练，不会发布。检查临时目录安装、自检和卸载结果。
- 在已验证的 main 提交上执行 `git tag -a vX.Y.Z -m "Shixin vX.Y.Z"`，再执行 `git push origin refs/tags/vX.Y.Z`。将 X.Y.Z 换成实际版本。标签会触发测试、打包和 GitHub Release 发布。
- 逐个下载 EXE 和 ZIP，核对 SHA256SUMS.txt。发布失败先检查 Actions 日志和已有附件。修复代码时发布新补丁版本，保留旧标签。
