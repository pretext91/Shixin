import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
from PySide6.QtWidgets import QSystemTrayIcon

from inbox import Inbox
from notify import instruction
from receiver import QApplication, Window


def frame(body, lead=""):
    return body, "", False, lead


def rule(members=()):
    return {"kind": "群聊", "members": list(members)}


class FollowUp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.db = Inbox(self.folder)
        self.db.approve({"A": rule(), "B": rule()})

    def test_return_to_chat(self):
        d = self.db
        d.update({"A": frame("旧"), "B": frame("B0")}, ("A", ["上条", "旧"]))
        d.update({"A": frame("最后"), "B": frame("B0")}, ("B", ["B0"]))
        d.update({"A": frame("最后")}, ("A", ["旧", "中间漏掉的考试", "最后"]))
        d.update({"A": frame("最后")}, ("A", ["旧", "中间漏掉的考试", "最后"]))
        self.assertCountEqual([x["text"] for x in d.rows], ["最后", "中间漏掉的考试"])

    def test_first_open(self):
        self.db.update({"A": frame("小王：旧消息")}, None)
        self.db.update(
            {"A": frame("小王：新消息")}, ("A", ["历史", "旧消息", "新增一", "新消息"])
        )
        self.assertEqual([x["text"] for x in self.db.rows], ["新消息", "新增一"])

    def test_no_anchor(self):
        self.db.update({"A": frame("旧")}, None)
        self.db.update({"A": frame("当前")}, ("A", ["不应导入", "当前"]))
        self.assertEqual([x["text"] for x in self.db.rows], ["当前"])

    def test_members(self):
        d = self.db
        d.approve({"A": rule(["李老师"])})
        d.update({"A": frame("旧")}, ("A", ["旧"]))
        d.update(
            {"A": frame("李老师：考试", "李老师：")}, ("A", ["旧", "未知发言", "考试"])
        )
        self.assertEqual([x["text"] for x in d.rows], ["考试"])

    def test_notify(self):
        w = Window(self.folder)
        w.tick_timer.stop()
        self.addCleanup(w.quit_bridge)

        self.assertIn(str(self.folder / "QQ重要消息.json"), instruction(w.alerts.path))
        self.assertNotIn("approved.json", instruction(w.alerts.path))
        w.data.add("A", "明天考试", "会话预览")
        w.data.add("A", "验证码：提交12345", "会话预览")
        w.data.add("A", "早", "会话预览")
        w.digest()
        self.assertEqual(len(json.loads(w.alerts.path.read_text("utf8"))["items"]), 1)
        w.alerts.push(w.data.rows)
        self.assertEqual(len(w.alerts.events), 1)
        with (
            patch.object(QSystemTrayIcon, "isVisible", return_value=True),
            patch.object(QSystemTrayIcon, "supportsMessages", return_value=True),
            patch.object(QSystemTrayIcon, "showMessage") as popup,
        ):
            w.alerts.flush()
            popup.assert_called_once()
            self.assertNotIn("考试", str(popup.call_args))
        w.alerts.open()
        self.assertTrue(w.isVisible())
        w.pause()
        self.assertEqual(
            json.loads(w.alerts.path.read_text("utf8"))["capture"], "paused"
        )
        w.alerts.push(w.data.rows)
        self.assertFalse(w.alerts.events)
