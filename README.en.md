![Shixin pixel mail route](docs/cover.png)

# Shixin · 拾信

[简体中文](README.md) · [Windows downloads](https://github.com/pretext91/Shixin/releases/latest) · [Roadmap](ROADMAP.md) · [Security](SECURITY.md)

Shixin watches selected conversations in the Windows QQ desktop app. It can notify you locally and keep a short history for optional hourly checks by Dot. You still read and reply in QQ. Shixin itself uses no model API key and opens no network port. The interface is in Chinese.

![Shixin with fictional conversations](docs/拾信.png)

## Install

Use Windows x64 with desktop QQ and Windows PowerShell. Download the **Setup** executable or extract the entire **win-x64.zip** and launch **Shixin.exe**. Both include Python. These builds are unsigned. Compare the output of `Get-FileHash .\filename.exe` with SHA256SUMS.txt from the same release. Quit previous versions before upgrading.

You can also paste this into an agent with local computer access.

```text
Install and verify Shixin from https://github.com/pretext91/Shixin following docs/agent-install.md. Enable local alerts only for QQ chats I approve. Ask before scheduling hourly checks in Dot.
```

## First run

1. Keep QQ’s recent chats visible. Open **接收名单** (allowlist) → **从 QQ 选择** (choose from QQ), select groups or friends and press **确认名单** (confirm). The first match sets a baseline. Only subsequent changes trigger alerts.
2. Use the yellow buttons for alert rules. Member filters require a separately identifiable sender in the preview. Desktop notifications show categories and counts. Closing the window can leave Shixin running in the tray. Use **退出拾信** to exit.
3. Optional Dot integration requires permission to access local files. Use **复制 Dot 指令** and send the instruction once to Dot. Confirm the two file timestamps and the hourly task in Dot. Keep ChatGPT running and the computer online. Model processing may use subscription quota. Shixin cannot verify that Dot ran.

![Allowlist with sample data](docs/名单.png)

## Limits and privacy

QQ previews may be truncated, merged, missed, duplicated or written by you. Hidden windows, muted chats and bursts can affect capture. Matching uses display names. Visible duplicates are skipped. Recheck the allowlist after renaming or switching accounts. Shixin does not open conversations or read QQ databases.

Data is plain text under `%LOCALAPPDATA%\Shixin\Preview`. **QQ重要消息.json** covers important items from the last 24 hours. **Dot上下文.json** covers up to 5,000 approved items over seven days. Cleanup requires Shixin to run. Muting desktop alerts still permits export to these files. Pause empties the two exports but keeps a recovery cache. Removal and uninstall cannot retract data already processed by Dot. Uninstall preserves local data.

## Develop

Use 64-bit CPython 3.11–3.13. Run `setup.cmd`, then `启动拾信.cmd`. Install the hashed requirements in requirements-dev.txt into .venv and run `scripts/check.ps1`. [Contributing](CONTRIBUTING.md) · [Build guide](docs/maintenance.md) · [Changes](CHANGELOG.md).

Source available under [MITNC-1.0](LICENSE). Read the restrictions before use or redistribution. Third-party components retain their own licenses.
