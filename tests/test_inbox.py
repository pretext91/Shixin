import base64
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QPushButton

from inbox import Inbox, scan
from receiver import STYLE, QApplication, Window


def rule(kind="群聊", members=()):
    return {"kind": kind, "members": list(members)}


def frame(text, lead=""):
    return (text, "", False, lead)


class InboxTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.db = Inbox(self.folder)

    def test_empty(self):
        with patch("inbox.subprocess.run") as proc:
            self.assertEqual(scan([]), ({}, None))
            proc.assert_not_called()
        self.assertFalse(self.db.add("未选", "你好", "会话预览"))

    def test_names_and_duplicate(self):
        n = base64.b64encode("小周".encode())
        with patch(
            "inbox.subprocess.run",
            return_value=SimpleNamespace(stdout=(b"name|" + n + b"\n") * 2 + b"done\n"),
        ) as proc:
            self.assertEqual(scan(), {"小周": 2})
            self.assertIn("-NamesOnly", proc.call_args.args[0])
        with patch(
            "inbox.subprocess.run",
            return_value=SimpleNamespace(
                stdout=(b"row|" + n + b"|YWJj||0|\n") * 2 + b"done\n"
            ),
        ):
            self.assertEqual(scan(["小周"]), ({"小周": None}, None))

    def test_approval(self):
        self.db.approve({"课程": rule(), "小李": rule("好友")})
        self.db.update({"课程": frame("之前")}, None)
        self.db.update(
            {"课程": frame("班长：明天调课", "班长："), "课程二": frame("明天考试")},
            None,
        )
        self.assertEqual(len(self.db.rows), 1)
        x = self.db.rows[0]
        self.assertEqual(
            (x["name"], x["sender"], x["text"], x["raw"]),
            ("课程", "班长", "明天调课", "班长：明天调课"),
        )
        self.db.save()
        self.assertEqual(Inbox(self.folder).rules, self.db.rules)
        self.db.approve({})
        self.assertFalse(self.db.add("小李", "消息", "会话预览"))
        self.assertEqual(len(self.db.rows), 1)

    def test_member(self):
        self.db.approve({"课程": rule(members=["老师"])})
        for raw, lead in [("老师：消息", ""), ("同学：消息", "同学："), ("未知", "")]:
            self.assertFalse(self.db.add("课程", raw, "会话预览", lead))
        self.assertTrue(self.db.add("课程", "老师：作业", "会话预览", "老师："))

    def test_burst(self):
        self.db.approve({"课程": rule()})
        self.db.update({"课程": frame("旧")}, ("课程", ["旧"]))
        self.db.update({"课程": frame("考试")}, ("课程", ["旧", "提交", "考试"]))
        self.assertEqual([x["text"] for x in self.db.rows], ["考试", "提交"])

    def test_source_dedup(self):
        self.db.approve({"好友": rule("好友")})
        self.assertFalse(self.db.add("好友", "通知", "未知来源"))
        self.assertTrue(self.db.add("好友", "通知", "聊天气泡"))
        self.assertFalse(self.db.add("好友", "通知", "会话预览"))


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")
        cls.app.setStyleSheet(STYLE)

    def test_explicit_choice(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = Window(Path(tmp))
            w.tick_timer.stop()
            w.resize(1000, 650)
            w.show()
            self.app.processEvents()
            w.sources.show()
            w.directory = {"好友A": 1, "群B": 1, "重名": 2}
            w.draw_sources()
            self.app.processEvents()
            b = w.options.itemWidget(w.options.item(0)).findChildren(QPushButton)[1]
            QTest.mouseClick(b, Qt.LeftButton)
            self.app.processEvents()
            self.assertFalse(w.data.rules)
            self.assertEqual(w.draft["好友A"]["kind"], "好友")
            self.assertFalse(
                w.options.itemWidget(w.options.item(2))
                .findChildren(QPushButton)[0]
                .isEnabled()
            )
            w.pick("群B", "群聊")
            w.confirm.click()
            self.assertEqual(len(w.data.rules), 2)
            w.next_scan = float("inf")
            w.queue.put(("scan", w.generation, ({"群B": frame("旧")}, None)))
            w.tick()
            w.queue.put(
                (
                    "scan",
                    w.generation,
                    ({"群B": frame("老师：明天开会", "老师：")}, None),
                )
            )
            w.tick()
            context = json.loads((Path(tmp) / "Dot上下文.json").read_text("utf8"))
            self.assertEqual(context["items"][0]["text"], "明天开会")
            self.assertFalse((Path(tmp) / "inbox.json").exists())
            w.pick("群B", "群聊")
            w.queue.put(
                ("scan", w.generation, ({"群B": frame("撤销后不得接收")}, None))
            )
            w.confirm.click()
            w.next_scan = float("inf")
            w.tick()
            self.assertEqual(len(w.data.rows), 0)
            self.assertEqual(
                json.loads((Path(tmp) / "QQ重要消息.json").read_text("utf8"))["items"],
                [],
            )
            w.quit_bridge()


if __name__ == "__main__":
    unittest.main()
