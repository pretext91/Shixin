"""Windows bridge. The UI thread owns approvals, notifications and file writes."""

import os
import queue
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QLockFile, Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDialog,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QSizePolicy,
    QVBoxLayout,
)

from design import (
    GREEN,
    INK,
    MUTED,
    RED,
    STYLE,
    box,
    button,
    label,
    line,
)
from inbox import Inbox, Reader, scan
from meadow import PAPER, Key, Route, Stitches, envelope, mailbox
from meadow import RED as CORAL
from notify import Alerts
from planner import MODES
from qq_digest import publish


def field(prompt):
    w = QLineEdit()
    w.setPlaceholderText(prompt)
    w.setClearButtonEnabled(True)
    return w


def listing():
    w = QListWidget()
    w.setResizeMode(QListWidget.ResizeMode.Adjust)
    w.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    w.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
    w.setSpacing(0)
    return w


def addrow(lst, w, h, value=None):
    row = QListWidgetItem()
    row.setSizeHint(w.sizeHint().expandedTo(w.minimumSizeHint()))
    size = row.sizeHint()
    size.setHeight(h)
    size.setWidth(1)
    row.setSizeHint(size)
    row.setData(Qt.UserRole, value)
    lst.addItem(row)
    lst.setItemWidget(row, w)
    return row


def elide(s, n=22):
    return s if len(s) <= n else s[: n - 1] + "…"


def chip(text, color=GREEN, bg="#ebefe6"):
    t = label(text, 12, color, True)
    t.setStyleSheet(
        t.styleSheet() + f"background:{bg};padding:3px 7px;border-radius:3px;"
    )
    return t


def paper_dialog(parent, title, caption):
    d = QDialog(parent)
    d.setWindowTitle(title)
    layout = QVBoxLayout(d)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(0)
    sky = Route(title=title, caption=caption, height=85)
    layout.addWidget(sky)
    panel, panel_layout = box(False, (22, 16, 22, 18), 12, PAPER)
    layout.addWidget(panel, 1)
    d.setMinimumWidth(418)
    return d, panel_layout


def dialog_keys(d, panel_layout, caption, save):
    panel_layout.addWidget(Stitches())
    bar, h = box(True, 0, 12)
    panel_layout.addWidget(bar)
    h.addStretch()
    h.addWidget(Key("取消", d.reject, PAPER, 78))
    ok = Key(caption, save, CORAL, 122)
    ok.setDefault(True)
    h.addWidget(ok)


def policy(w, name):
    rule = w.draft[name]
    d, panel_layout = paper_dialog(w.sources, "会话提醒", "ALERTS")
    panel_layout.addWidget(label(name, 16, GREEN, True, True))
    c = QComboBox()
    c.addItems(MODES)
    c.setCurrentText(rule.get("mode", MODES[0]))
    panel_layout.addWidget(c)
    f = QLineEdit("，".join(rule.get("words", [])))
    panel_layout.addWidget(f)
    note = label("", 13, MUTED, wrap=True)
    panel_layout.addWidget(note)

    def refresh():
        m = c.currentText()
        f.setVisible(m in MODES[2:4])
        f.setPlaceholderText(
            "输入群昵称，多个用逗号分隔" if m == "仅提及" else "如 作业，考试，调课"
        )
        note.setText(
            {
                "仅提及": "匹配正文里的 @昵称 和 @全体成员，预览省略提及时可能漏报。",
                "关键词": "任意关键词命中即提醒。",
                "晚报": "每天 21:00 合并提示当日新增消息数量。",
                "静默": "不弹出新消息提醒，仍供 Dot 定时检查。",
            }.get(m, "连续到达的消息合并为一次电脑提示。")
            + "\n仅影响本机新消息提示，不更改接收名单、Dot 读取范围。"
        )

    c.currentIndexChanged.connect(refresh)
    refresh()

    def save():
        words = list(
            dict.fromkeys(
                i.strip().lstrip("@")
                for i in f.text().replace("，", ",").split(",")
                if i.strip().lstrip("@")
            )
        )
        if c.currentText() == "关键词" and not words:
            return w.warn("请填写关键词")
        w.draft[name] = dict(rule, mode=c.currentText(), words=words)
        d.accept()
        w.draw_sources()

    dialog_keys(d, panel_layout, "应用到草稿", save)
    d.resize(438, 350)
    d.exec()


class Window(QMainWindow):
    def __init__(self, folder):
        super().__init__()
        self.setWindowTitle("拾信   /   QQ 与 Dot")
        self.setWindowIcon(QIcon(mailbox()))
        self.setMinimumSize(480, 386)
        self.resize(500, 386)
        self.data = Inbox(folder)
        self.queue = queue.Queue()
        self.generation = 0
        self.busy = False
        self.collector = Reader()
        self.capture = "starting"
        self.paused = False
        self.directory = {}
        self.draft = {}
        self.is_loading = False
        self.next_scan = 0
        self.last_digest = 0
        self.exiting = False
        self.paused = self.data.standby.exists()
        self.bad = None
        self.health_alert = False
        self.last_evening = ""
        self.alerts = Alerts(self)
        page, v = box(False, 0, 0, PAPER)
        self.setCentralWidget(page)
        self.route = Route()
        v.addWidget(self.route)
        panel, panel_layout = box(False, (26, 0, 26, 0), 0)
        v.addWidget(panel, 1)
        top, h = box(True, 0, 8)
        panel_layout.addWidget(top, 4)
        left, a = box(False, 0, 0)
        h.addWidget(left, 1)
        a.addStretch(3)
        self.state = label("", 21, INK, True)
        self.state.setStyleSheet(
            self.state.styleSheet() + "font-family:SimHei;font-weight:bold;"
        )
        self.stat = label("", 13, GREEN)
        a.addWidget(self.state)
        a.addStretch(2)
        a.addWidget(self.stat)
        a.addStretch(3)
        a.addWidget(self.alerts.toggle)
        a.addStretch(3)
        right, b = box(False, 0, 0)
        h.addWidget(right)
        b.addStretch()
        b.addWidget(Key("接收名单", self.manage, "#ffdc7c", 110))
        b.addSpacing(10)
        self.pause_btn = Key("暂停接收", self.pause, PAPER, 110)
        b.addWidget(self.pause_btn)
        b.addStretch()
        panel_layout.addWidget(Stitches())
        middle, m = box(True, 0, 8)
        panel_layout.addWidget(middle, 3)
        info, t = box(False, 0, 0)
        m.addWidget(info, 1)
        t.addStretch(2)
        title = label("Dot 定时检查", 19, INK, True)
        title.setStyleSheet(title.styleSheet() + "font-family:SimHei;font-weight:bold;")
        t.addWidget(title)
        t.addStretch(1)
        self.report = label("", 13, GREEN, wrap=True)
        t.addWidget(self.report)
        t.addStretch(2)
        m.addWidget(self.alerts.copy)
        divider = line()
        divider.setFixedHeight(2)
        divider.setStyleSheet("background:#253749;")
        panel_layout.addWidget(divider)
        footer, h = box(True)
        panel_layout.addWidget(footer)
        footer.setFixedHeight(49)
        self.alerts.last.setText(
            "关窗后在托盘运行"
            if self.alerts.tray.isSystemTrayAvailable()
            else "没有可用托盘，关闭即退出"
        )
        h.addWidget(self.alerts.last, 1)
        h.addWidget(button("退出拾信", self.quit_bridge, "plain"))
        self.sources = QDialog(self)
        self.sources.setWindowTitle("拾信  /  接收名单")
        self.sources.resize(940, 635)
        self.sources.setMinimumSize(825, 530)
        self.make_sources()
        self.sync()
        self.digest()
        self.tick_timer = QTimer(self)
        self.tick_timer.timeout.connect(self.tick)
        self.tick_timer.start(350)

    def manage(self):
        self.undo()
        self.banner.sync(self.route.state)
        self.sources.exec()

    def make_sources(self):
        outer = QVBoxLayout(self.sources)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.banner = Route(title="接收名单", caption="CONTACTS", height=94)
        outer.addWidget(self.banner)
        frame, v = box(False, (24, 17, 24, 16), 13, PAPER)
        outer.addWidget(frame, 1)
        bar, h = box(True, 0, 12)
        v.addWidget(bar)
        self.find = field("搜索群名或好友备注")
        self.find.textChanged.connect(self.draw_sources)
        h.addWidget(self.find, 1)
        self.scope = QComboBox()
        self.scope.addItems(["全部会话", "已选群聊", "已选好友", "尚未选择"])
        self.scope.currentIndexChanged.connect(self.draw_sources)
        h.addWidget(self.scope)
        h.addSpacing(6)
        h.addWidget(Key("手动添加", self.manual, "#ffdc7c", 104))
        self.discover_btn = Key("从 QQ 选择", self.discover, CORAL, 124)
        h.addWidget(self.discover_btn)
        v.addWidget(Stitches())
        body, h = box(True, 0, 18)
        v.addWidget(body, 1)
        main, m = box(False, 0, 10)
        h.addWidget(main, 6)
        left_title, lt = box(True)
        lt.addWidget(label("可选会话", 17, INK, True))
        lt.addStretch()
        m.addWidget(left_title)
        self.hint = label(
            "仅获取会话名称，确认名单后才接收消息。", 12, GREEN, wrap=True
        )
        m.addWidget(self.hint)
        self.options = listing()
        self.options.setSelectionMode(QAbstractItemView.NoSelection)
        m.addWidget(self.options, 1)
        self.empty, e = box(False, 0, 10)
        m.addWidget(self.empty, 1)
        e.addStretch()
        art = label()
        art.setPixmap(mailbox())
        e.addWidget(art, 0, Qt.AlignCenter)
        self.empty_title = label("先挑出想收到的消息", 19, INK, True)
        e.addWidget(self.empty_title, 0, Qt.AlignCenter)
        self.empty_tip = label("从 QQ 选择最近会话，或手动填写名称。", 13, MUTED)
        e.addWidget(self.empty_tip, 0, Qt.AlignCenter)
        e.addStretch()
        h.addWidget(line(True))
        side, r = box(False, 0, 12)
        h.addWidget(side, 5)
        title, a = box(True)
        r.addWidget(title)
        a.addWidget(label("已选会话", 17, INK, True))
        a.addStretch()
        self.n = label("", 14, GREEN, True)
        a.addWidget(self.n)
        self.help, hints = box(False, (14, 16, 12, 16), 9, "#ffedbc")
        r.addWidget(self.help)
        for i, (name, desc) in enumerate(
            [
                ("选择会话", "从 QQ 导入名称，或手动添加。"),
                ("区分群聊和好友", "选择类型后可限定群内发言人。"),
                ("确认名单", "首次检查不收录旧预览。"),
            ],
            1,
        ):
            hints.addWidget(label("0" + str(i) + "    " + name, 14, GREEN, True))
            hints.addWidget(label(desc, 13, MUTED, wrap=True))
            if i < 3:
                hints.addSpacing(8)
        self.chosen = listing()
        self.chosen.setSelectionMode(QAbstractItemView.NoSelection)
        r.addWidget(self.chosen, 1)
        self.why = label("名单为空时，拾信不读取 QQ 消息。", 13, MUTED, wrap=True)
        r.addWidget(self.why)
        v.addWidget(Stitches())
        footer, f = box(True, 0, 12)
        v.addWidget(footer)
        self.notice = label("", 13, GREEN, wrap=True)
        f.addWidget(self.notice, 1)
        self.revert = Key("撤销更改", self.undo, PAPER, 110)
        f.addWidget(self.revert)
        self.confirm = Key("确认名单", self.accept_rules, CORAL, 116)
        f.addWidget(self.confirm)
        self.undo()

    def undo(self):
        self.draft = {k: dict(v) for k, v in self.data.rules.items()}
        self.draw_sources()

    def manual(self):
        d, panel_layout = paper_dialog(self.sources, "手动添加", "NEW CONTACT")
        name = field("QQ 中显示的完整会话名")
        panel_layout.addWidget(name)
        kind = QComboBox()
        kind.addItems(["群聊", "好友"])
        panel_layout.addWidget(kind)
        note = label("添加到草稿后，点击「确认名单」生效。", 13, GREEN, wrap=True)
        panel_layout.addWidget(note)

        def save():
            n = name.text().strip()
            if not n:
                return note.setText("请先填写会话名称。")
            if self.directory.get(n, 1) > 1:
                return note.setText("QQ 中有重名会话，请先设置不同的备注。")
            if n in self.draft:
                return note.setText("已在名单内，可直接修改现有会话。")
            self.directory[n] = 1
            self.draft[n] = {"kind": kind.currentText(), "members": []}
            self.find.clear()
            self.scope.setCurrentIndex(0)
            self.draw_sources()
            d.accept()

        dialog_keys(d, panel_layout, "添加到草稿", save)
        name.setFocus()
        d.exec()

    def discover(self):
        self.discover_btn.setEnabled(False)
        self.hint.setText("正在读取最近会话名称…")

        def worker():
            try:
                result = scan(None)
            except Exception:
                result = None
            self.queue.put(("directory", result))

        threading.Thread(target=worker, daemon=True).start()

    def pick(self, name, kind):
        if self.draft.get(name, {}).get("kind") == kind:
            self.draft.pop(name)
        else:
            self.draft[name] = {"kind": kind, "members": []}
        self.draw_sources()

    def members(self, name):
        info = self.draft[name]
        d, panel_layout = paper_dialog(self.sources, "群内发言人", "GROUP MEMBERS")
        panel_layout.addWidget(label(name, 16, GREEN, True, True))
        panel_layout.addWidget(
            label(
                "每行一个群内显示名。留空接收全群消息，指定后跳过无法识别发言人的消息。",
                13,
                MUTED,
                wrap=True,
            )
        )
        entry = QPlainTextEdit()
        entry.setPlainText("\n".join(info["members"]))
        entry.setPlaceholderText("全部成员")
        panel_layout.addWidget(entry)
        dialog_keys(d, panel_layout, "应用到草稿", d.accept)
        if d.exec():
            raw = entry.toPlainText()
            self.draft[name] = dict(
                info,
                members=list(
                    dict.fromkeys(s.strip() for s in raw.splitlines() if s.strip())
                ),
            )
            self.draw_sources()

    def draw_sources(self, *_):
        pos = self.options.verticalScrollBar().value()
        self.options.clear()
        chosen_pos = self.chosen.verticalScrollBar().value()
        self.chosen.clear()
        names = list(dict.fromkeys([*self.directory, *self.data.rules, *self.draft]))
        count = 0
        needle = self.find.text().strip().casefold()
        for name in names:
            kind = self.draft.get(name, {}).get("kind", "")
            if needle not in name.casefold() or self.scope.currentIndex() not in (
                0,
                {"群聊": 1, "好友": 2, "": 3}[kind],
            ):
                continue
            row, panel_layout = box(True, (2, 5, 3, 5), 7)
            duplicate = self.directory.get(name, 0) > 1
            mail = label()
            mail.setPixmap(envelope(bool(kind)))
            panel_layout.addWidget(mail)
            lab = label(elide(name, 14), 14, INK, bool(kind))
            lab.setToolTip(name)
            lab.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            panel_layout.addWidget(lab, 1)
            if duplicate:
                panel_layout.addWidget(chip("重名", RED, "#f9e9df"))
            for opt in ("群聊", "好友"):
                b = Key(
                    opt, lambda n=name, k=opt: self.pick(n, k), PAPER, 59, compact=True
                )
                b.setCheckable(True)
                b.setChecked(kind == opt)
                b.setEnabled(not duplicate)
                panel_layout.addWidget(b)
            addrow(self.options, row, 53)
            count += 1
        self.options.verticalScrollBar().setValue(pos)
        self.options.setVisible(bool(count))
        self.empty.setVisible(not count)
        self.empty_title.setText("没有匹配的会话" if names else "先挑出想收到的消息")
        self.empty_tip.setText(
            "试试其他名称或筛选条件。"
            if names
            else "从 QQ 选择最近会话，或手动填写名称。"
        )
        groups = sum(v["kind"] == "群聊" for v in self.draft.values())
        self.n.setText(f"{groups} 群  /  {len(self.draft) - groups} 好友")
        for name, rule in self.draft.items():
            row, panel_layout = box(False, (2, 5, 2, 5), 0)
            bar, t = box(True, 0, 4)
            panel_layout.addWidget(bar)
            lab = label(elide(name, 12), 14, INK, True)
            lab.setToolTip(name)
            t.addWidget(lab, 1)
            t.addWidget(
                button("移除", lambda n=name, k=rule["kind"]: self.pick(n, k), "danger")
            )
            bottom, z = box(True, 0, 7)
            panel_layout.addWidget(bottom)
            state = (
                "待确认"
                if self.data.rules.get(name) != rule
                else self.data.status.get(name, "等待检查")
            )
            z.addWidget(label(rule["kind"] + " · " + state, 12, GREEN, wrap=True), 1)
            z.addWidget(
                Key(
                    rule.get("mode", "重要提醒"),
                    lambda n=name: policy(self, n),
                    "#ffdc7c",
                    82,
                    compact=True,
                )
            )
            if rule["kind"] == "群聊":
                q = len(rule["members"])
                z.addWidget(
                    Key(
                        f"仅 {q} 人" if q else "全部成员",
                        lambda n=name: self.members(n),
                        PAPER,
                        82,
                        compact=True,
                    )
                )
            addrow(self.chosen, row, 76)
        self.chosen.verticalScrollBar().setValue(chosen_pos)
        self.help.setVisible(not self.draft)
        self.why.setText(
            "黄色按钮设置提醒，群聊可限定发言人。"
            if self.draft
            else "名单为空时，拾信不读取 QQ 消息。"
        )
        changed = self.draft != self.data.rules
        self.notice.setText(
            "尚未生效，确认后替换当前名单。"
            if changed
            else "按完整名称匹配，重名跳过。"
        )
        self.confirm.setEnabled(changed)
        self.revert.setEnabled(changed)

    def accept_rules(self):
        self.collector.close()
        self.alerts.clear()
        self.capture = "starting"
        self.generation += 1
        self.next_scan = 0
        try:
            self.data.approve(self.draft.copy())
        except (ValueError, OSError):
            return self.warn("未能保存名单，请检查会话名和本地目录。")
        if not self.data.rules:
            self.paused = False
        self.sync()
        self.digest()
        self.draw_sources()
        self.sources.accept()

    def warn(self, msg):
        QMessageBox.warning(self, "拾信", msg)

    def pause(self):
        self.paused = not self.paused
        self.collector.close()
        self.alerts.clear()
        self.bad = None
        self.health_alert = False
        self.capture = "starting"
        self.generation += 1
        self.data.reset()
        if self.paused:
            self.data.status = {k: "已暂停" for k in self.data.rules}
        self.draw_sources()
        self.next_scan = 0
        self.sync()
        self.digest()

    def sync(self):
        self.alerts.pause_action.setText("恢复接收" if self.paused else "暂停接收")
        self.alerts.pause_action.setEnabled(bool(self.data.rules))
        count = len(self.data.rules)
        self.pause_btn.setEnabled(bool(count))
        self.route.sync("paused" if self.paused else self.capture)
        self.pause_btn.setText("恢复接收" if self.paused else "暂停接收")
        self.state.setText(
            "已暂停"
            if self.paused
            else f"正在检查 {count} 个会话"
            if count
            else "尚未接收"
        )
        self.stat.setText(
            "恢复后继续接收"
            if self.paused
            else "仅保存到本机"
            if count
            else "确认名单后开始"
        )

    def digest(self):
        self.last_digest = time.monotonic()
        cap = (
            "empty"
            if not self.data.rules
            else "paused"
            if self.paused
            else self.capture
        )
        try:
            self.data.prune()
            if self.paused:
                publish(self.data.standby, self.data.rows, context_only=True)
            n = publish(self.data.path, self.data.rows, capture=cap)
            if not self.paused:
                self.data.standby.unlink(missing_ok=True)
            self.report.setToolTip(
                f"本机更新于 {datetime.now():%H:%M:%S}，共 {n} 条。最多保留 7 天、5000 条。Dot 的检查状态请在 Dot 对话中核实。"
            )
            self.report.setText(
                "已暂停，Dot 文件已清空"
                if self.paused
                else "本机已更新   ·   保留 7 天上下文"
            )
        except OSError:
            self.last_digest = time.monotonic() - 55
            self.report.setText("更新失败，Dot 可能仍读到旧文件。正在重试。")

    def check(self, now):
        if self.capture == "ok":
            self.bad = None
            self.health_alert = False
        elif self.bad is None:
            self.bad = now
        elif (
            now - self.bad >= 60
            and not self.health_alert
            and self.alerts.toggle.isChecked()
        ):
            self.health_alert = True
            self.alerts.tray.showMessage(
                "拾信", "部分会话持续无法读取，请检查 QQ 最近列表。"
            )
        dt = datetime.now()
        if (
            dt.hour == 21
            and self.last_evening != str(dt.date())
            and self.alerts.toggle.isChecked()
        ):
            self.last_evening = str(dt.date())
            n = sum(
                1
                for x in self.data.rows
                if datetime.fromtimestamp(x["created"]).date() == dt.date()
                and self.data.rules.get(x["name"], {}).get("mode") == "晚报"
            )
            if n:
                self.alerts.tray.showMessage("拾信", f"晚报会话今日共 {n} 条消息")

    def tick(self):
        now = time.monotonic()
        if now - self.last_digest >= 60:
            self.digest()
        while not self.queue.empty():
            kind, *args = self.queue.get()
            if kind == "directory":
                self.discover_btn.setEnabled(True)
                if args[0] is None:
                    self.hint.setText("读取失败，请展开 QQ 最近列表，或手动添加。")
                else:
                    self.directory = args[0]
                    self.hint.setText(
                        f"找到 {len(self.directory)} 个名称。点击「群聊」或「好友」选择类型，再次点击取消。"
                    )
                    self.find.clear()
                    self.scope.setCurrentIndex(0)
                    self.draw_sources()
            else:
                self.busy = False
                g, result = args
                if g != self.generation or self.paused:
                    continue
                self.next_scan = now + (3 if result is None else 0.9)
                was = self.capture
                self.capture = "unavailable"
                if result is None:
                    self.state.setText("等待 QQ 窗口")
                    self.stat.setText("展开最近会话列表")
                    self.data.chat = None
                    self.data.status = {n: "等待读取" for n in self.data.rules}
                else:
                    found = sum(bool(result[0].get(n)) for n in self.data.rules)
                    self.capture = (
                        "ok"
                        if found == len(self.data.rules)
                        else "partial"
                        if found
                        else "unavailable"
                    )
                    added = self.data.update(*result)
                    if added:
                        self.digest()
                        self.alerts.push(self.data.rows[:added])
                    self.state.setText(f"{found} / {len(self.data.rules)}  会话已匹配")
                    self.stat.setText(
                        "最近检查   " + datetime.now().strftime("%H:%M:%S")
                    )
                self.route.sync(self.capture)
                if self.sources.isVisible():
                    self.banner.sync(self.capture)
                self.check(now)
                if self.capture != was:
                    self.digest()
                if (
                    self.sources.isVisible()
                    and QApplication.activeModalWidget() == self.sources
                ):
                    self.draw_sources()
        if (
            self.data.rules
            and not self.paused
            and not self.busy
            and now >= self.next_scan
        ):
            self.busy = True

            def worker(g, names):
                try:
                    result = self.collector.read(names)
                except Exception:
                    result = None
                self.queue.put(("scan", g, result))

            threading.Thread(
                target=worker,
                args=(self.generation, list(self.data.rules)),
                daemon=True,
            ).start()

    def quit_bridge(self):
        self.exiting = True
        self.close()
        QApplication.quit()

    def closeEvent(self, event):
        if (
            not self.exiting
            and self.alerts.tray.isVisible()
            and self.alerts.tray.isSystemTrayAvailable()
        ):
            self.hide()
            event.ignore()
            return
        self.tick_timer.stop()
        self.collector.close()
        self.alerts.clear()
        self.alerts.tray.hide()
        event.accept()


def run():
    if "--smoke-test" in sys.argv:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    if "--smoke-test" in sys.argv:
        from tempfile import TemporaryDirectory

        from PySide6.QtGui import QImage

        with TemporaryDirectory() as tmp:
            base = Path(__file__).parent
            if not (base / "qq_preview.ps1").is_file():
                sys.exit(2)
            for asset in ("tick.svg", "chevron.svg"):
                if QImage(str(base / asset)).isNull():
                    sys.exit(3)
            window = Window(Path(tmp))
            window.tick_timer.stop()
            window.show()
            app.processEvents()
            ok = not window.grab().isNull()
            window.quit_bridge()
            sys.exit(0 if ok else 4)
    folder = Path(os.environ["LOCALAPPDATA"]) / "Shixin" / "Preview"
    folder.mkdir(exist_ok=True, parents=True)
    lock = QLockFile(str(folder / "app.lock"))
    if not lock.tryLock(100):
        QMessageBox.information(None, "拾信", "已有拾信预览版在运行。")
        return
    try:
        window = Window(folder)
    except Exception:
        QMessageBox.critical(
            None, "拾信", "无法读取本地数据，未开始接收。请检查 " + str(folder)
        )
        return
    if "--startup" not in sys.argv or not window.alerts.tray.isVisible():
        window.show()
    app.exec()


if __name__ == "__main__":
    run()
