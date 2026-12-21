import base64
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
from inbox import Bubble, Inbox, decode, display_sender


class PreviewTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.db = Inbox(Path(t.name))
        self.db.approve({"群": {"kind": "群聊"}, "甲": {"kind": "好友"}})

    def test_preview_bubble(self):
        def enc(s):
            return base64.b64encode(s.encode()).decode()

        text = "同学们，https://example.org/1\n务必填报@全体成员"
        raw = "老师：" + text.replace("\n", " ")
        packet = f"row|{enc('群')}|{enc(raw)}|{enc('18:10')}|0|{enc('老师：')}\nbubble|{enc('群')}|{enc('老师')}:{enc(text)}\ndone\n"
        self.db.update({"群": ("旧", "18:01", False, "")}, None)
        self.assertEqual(self.db.update(*decode(packet.encode(), ["群"])), 1)
        (x,) = self.db.rows
        self.assertEqual(
            (x["sender"], x["text"], x["kind"], x["basis"]),
            ("老师", text, "待办", "QQ 头像"),
        )
        x["created"] -= 180
        self.assertFalse(self.db.add("群", raw, "会话预览", "老师：", "18:10"))
        self.assertTrue(
            self.db.add("群", Bubble(text, "乙"), "聊天气泡", stamp="18:10")
        )

    def test_digits(self):
        for body in ["测试", "测试1", "1"]:
            self.assertTrue(self.db.add("甲", body, "会话预览", stamp="18:10"))
        self.assertEqual(display_sender(self.db.rows[0]), "私聊对象    甲")
        self.assertFalse(self.db.add("甲", "测 试1", "会话预览", stamp="18:10"))
        self.assertTrue(self.db.add("甲", Bubble("回复", ""), "聊天气泡"))
        self.assertEqual(self.db.rows[0]["sender"], "甲")
        self.assertEqual(display_sender(self.db.rows[0]), "私聊对象    甲")

    def test_no_guess(self):
        self.db.add("群", "今晚18:00开会", "会话预览")
        self.assertEqual(self.db.rows[0]["sender"], "")
        self.assertEqual(self.db.rows[0]["text"], "今晚18:00开会")
