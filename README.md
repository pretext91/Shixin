![拾信像素邮路](docs/cover.png)

# 拾信 Shixin

[English](README.en.md) · [下载 Windows 版](https://github.com/pretext91/Shixin/releases/latest) · [路线图](ROADMAP.md)

**让 Windows QQ 的重要消息及时提醒你，并为 Dot 留下短期上下文。**

Windows x64 · 安装版与便携版已包含 Python · [MITNC-1.0](LICENSE)

![拾信像素邮路主窗口，使用虚构数据演示](docs/拾信.png)

你选择需要关注的群聊、好友或群成员。拾信从 QQ 最近会话中读取可见的新消息，合并电脑通知。聊天和回复仍在 QQ 中完成。Dot 是可选项，拾信自身无需 API 密钥。

**源码可用，欢迎协作。** 请先阅读 [许可](LICENSE) 和 [贡献指南](CONTRIBUTING.md)。[更新记录](CHANGELOG.md) · [隐私与安全](SECURITY.md) · [架构与文件格式](docs/maintenance.md)

## 交给 Agent 安装

复制下面这句话给能操作电脑的 Agent。

```text
请从 https://github.com/pretext91/Shixin 安装并验证拾信。只接收我确认的 QQ 会话，开启电脑提醒，经我授权后配置 Dot 每小时检查。
```

Agent 请按[安装与验收说明](docs/agent-install.md)执行。

## 安装与启动

在装有桌面 QQ 和 Windows PowerShell 的 Windows x64 电脑上，从[最新版](https://github.com/pretext91/Shixin/releases/latest)下载一种即可。

- **安装版** 选文件名带 Setup 的 EXE，安装后从开始菜单打开 Shixin。
- **便携版** 选文件名以 win-x64.zip 结尾的压缩包，完整解压后打开 Shixin.exe。

当前发行包未签名。运行前在 PowerShell 用 `Get-FileHash .\下载的文件名` 对照同一版本的 SHA256SUMS.txt。升级前请用「退出拾信」关闭旧版。三种启动方式共用同一份本机数据，卸载会保留名单与缓存。

### 从源码启动

1. 在 Windows x64 上安装 64 位 CPython 3.11、3.12 或 3.13，确保终端能运行 `python --version`。需要系统 Windows PowerShell 和桌面版 QQ。
2. 下载并解压源码，进入项目根目录。首次运行 `setup.cmd` 创建独立环境并安装带哈希校验的依赖。首次安装需要联网或预先准备好 wheel。
3. 双击 **启动拾信.cmd**。系统托盘可用时，关闭窗口会保持后台接收。完全退出请使用「退出拾信」。

## 选择会话

打开 QQ 最近会话列表，在拾信点「接收名单」→「从 QQ 选择」。这一步只列出可见的会话名称。选定群聊或好友后点「确认名单」。新出现的会话默认关闭，首次匹配建立基线，之后的新消息才参与提醒。

![用虚构会话演示接收名单](docs/名单.png)

黄色按钮设置本机提醒策略，群聊还能限定发言人。系统通知只提示数量与类别。Windows 通知权限和专注模式可能影响显示。

## 可选的 Dot 定时检查

1. 在 ChatGPT 桌面端给自己的 Dot 允许本机访问。点「复制 Dot 指令」并发给 Dot 一次，确认它验证两个文件并更新同名小时任务。旧指令只读取一份摘要，升级后需更新。任务由 Dot 创建，拾信看不到它是否执行。电脑需在线并运行 ChatGPT。参见 [Dot 本机访问说明](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot)。
2. 请检查 Dot 首次反馈的文件更新时间、条数和任务状态。若不支持定时访问本机，电脑通知仍可独立使用。使用已有订阅可能消耗额度。拾信本身不调用模型、不开放网络端口。

## 本机数据和边界

运行数据明文保存在 `%LOCALAPPDATA%\Shixin\Preview`，请勿提交到仓库。Dot 在用户授权后读取的消息会进入模型处理。

- `approved.json` 存放名单和会话策略。策略只控制电脑提示，静默不会移除 Dot 的读取范围。限制群成员时只接收 QQ 预览里独立分段、名称完全匹配的发言人。
- `QQ重要消息.json` 包含最近 24 小时规则判定的重要事项。`Dot上下文.json` 包含最多 7 天、最近 5000 条名单内消息。两份按 id 去重。新消息到达时更新，并在运行中约每分钟刷新。过期清理依赖程序运行，退出后文件仍在本机。尽力跳过常见验证码和密码提示，不能保证覆盖所有敏感文字。
- 暂停时两份供读文件内容置空，保留本地恢复缓存。恢复时重新检查名单和期限。确认移除会话后从这两份文件剔除其记录。不会清除旧备份或 Dot 之前已读的内容。
- 旧版 inbox.json 停止追加。首次升级仅延续已列入旧摘要且当前仍符合条件的记录，沿用原事件编号。没有自动导入此前所有聊天。
- 仅按 QQ 最近列表显示名称匹配。可见同名跳过，改名或切换账号需复核。隐藏窗口、免打扰、快速刷屏和预览截断都可能造成漏收或重复。预览可能来自自己，消息时间、发言人和关联事项需要核实。拾信不自动打开会话，不提取 QQ 数据库，不支持自动回复。
- 短期上下文用于核对补充通知及改期，无法保证 Dot 跨任务保留长期记忆。电脑端即时提醒与 Dot 定时检查独立。

## 开发与测试

查看 [CONTRIBUTING.md](CONTRIBUTING.md)。测试使用临时目录和虚构消息，开发环境通过 `scripts/check.ps1` 统一检查。CI 配置覆盖 Python 3.11、3.12 与 3.13。

## 许可

采用 [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)，来自 [the-shop/mitnc](https://github.com/the-shop/mitnc)。具体范围以 LICENSE 为准，第三方组件遵循各自许可。
