import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
from inbox import Inbox
from notify import instruction
from qq_digest import publish, restore
from receiver import QApplication, Window


class Bridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.d = Path(temp.name)
        self.db = Inbox(self.d)
        self.db.approve({"群": {"kind": "群聊", "members": []}})
        self.history = self.db.path
        self.news = self.d / "QQ重要消息.json"

    def add(self, s):
        return self.db.add("群", "老师：" + s, "会话预览", "老师：")

    def items(self, p):
        return json.loads(p.read_text("utf8"))["items"]

    def test_projection(self):
        self.add("聊天")
        self.add("考试" + "1" * 800)
        self.assertFalse(self.add("验证码：考试"))
        self.db.save()
        self.assertEqual(len(self.items(self.history)), 2)
        self.assertEqual(len(self.items(self.news)), 1)
        self.assertEqual(self.items(self.history)[1], self.items(self.news)[0])
        self.assertEqual(len(self.items(self.news)[0]["text"]), 802)
        self.assertEqual(Inbox(self.d).rows[0]["eventId"], self.db.rows[0]["eventId"])
        self.assertFalse((self.d / "inbox.json").exists())

    def test_retention(self):
        self.add("考试")
        self.db.rows[0]["created"] -= 2 * 86400
        self.add("开会")
        self.db.rows[0]["created"] -= 8 * 86400
        self.db.save()
        self.assertFalse(self.items(self.news))
        self.assertEqual([v["text"] for v in self.items(self.history)], ["考试"])
        self.assertFalse(restore(self.history, time.time() + 6 * 86400))

    def test_legacy(self):
        self.add("考试")
        self.add("聊天")
        old = self.d / "inbox.json"
        saved = json.dumps(self.db.rows)
        old.write_text(saved, "utf8")
        publish(self.history, self.db.rows)
        self.history.unlink()
        db = Inbox(self.d)
        self.assertEqual([v["text"] for v in db.rows], ["考试"])
        db.save()
        self.assertEqual(old.read_text("utf8"), saved)

    def test_restriction(self):
        self.add("考试")
        self.db.approve({"群": {"kind": "群聊", "members": ["同学"]}})
        self.db.save()
        self.assertFalse(self.items(self.history))
        self.assertFalse(self.items(self.news))

    def test_pause_restart(self):
        self.add("考试")
        self.db.save()
        w = Window(self.d)
        w.tick_timer.stop()
        w.pause()
        w.quit_bridge()
        self.assertFalse(self.items(self.history))
        self.assertFalse(self.items(self.news))
        w = Window(self.d)
        w.tick_timer.stop()
        self.addCleanup(w.quit_bridge)
        self.assertTrue(w.paused)
        w.pause()
        self.assertEqual(self.items(self.history)[0]["text"], "考试")
        self.assertFalse(w.data.standby.exists())

    def test_prompt(self):
        s = instruction(self.news)
        self.assertIn(str(self.history), s)
        self.assertIn("每小时", s)
        self.assertNotIn("inbox.json", s)
