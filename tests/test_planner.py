import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
from inbox import Inbox, aligns
from planner import deadline, wanted


class Planning(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.db = Inbox(Path(t.name))
        self.db.approve({"课": {"kind": "群聊", "members": []}})

    def add(self, s, who="师"):
        self.assertTrue(self.db.add("课", who + "：" + s, "会话预览", who + "："))
        return self.db.rows[0]

    def test_badge(self):
        import base64

        from inbox import decode

        def enc(x):
            return base64.b64encode(x.encode()).decode()

        def packet(flag):
            return decode(
                f"row|{enc('课')}|{enc('师：你好')}|{enc('16:21')}|0|{enc('师：')}|{flag}\ndone\n".encode(),
                ["课"],
            )

        self.db.rules["课"]["mode"] = "仅提及"
        self.db.update({"课": ("旧", "16:20", False, "")}, None)
        self.assertEqual(self.db.update(*packet(1)), 1)
        self.assertTrue(wanted(self.db.rows[0], self.db.rules))
        self.assertEqual(self.db.update(*packet(0)), 0)
        self.assertEqual(self.db.rows[0]["text"], "你好")

    def test_dates(self):
        now = datetime(2026, 12, 20)
        for s, r in [
            ("明天下午两点半上课", "2026-12-21 14:30"),
            ("本周六 9:00", "2026-12-19 09:00"),
            ("今晚23:00前填表，晚点名", "2026-12-20 23:00"),
            ("下周一上午十点开会", "2026-12-21 10:00"),
            ("1月3日 12:10", "2027-01-03 12:10"),
            ("25:60", ""),
            ("三点名", ""),
        ]:
            self.assertEqual(deadline(s, now), r, s)

    def test_revision(self):
        old = self.add("明天下午两点上课")
        old["alarm"] = old["at"][:-5] + "13:45"
        x = self.add("改到三点")
        self.assertEqual(old["eventId"], x["review"])
        self.assertFalse(old["done"])
        self.assertTrue(x["at"].endswith("15:00"))
        self.assertEqual(x["thread"], old["eventId"])

    def test_ambiguous(self):
        self.add("明天10:00考试")
        self.assertNotIn("review", self.add("改到三点", "其他"))
        self.add("明天15:00开会")
        self.assertNotIn("review", self.add("改到九点"))

    def test_policy(self):
        x = self.add("请@小明查看课表")
        r = self.db.rules["课"]
        for mode, expected in [
            ("静默", False),
            ("每条提醒", True),
            ("仅提及", True),
            ("关键词", True),
            ("晚报", False),
        ]:
            r.update(mode=mode, words=["小明"])
            self.assertEqual(wanted(x, self.db.rules), expected)
        r.update(mode="每条提醒")
        self.assertFalse(wanted(dict(x, text="验证码1234"), self.db.rules))
        self.assertFalse(wanted(x, {}))

    def test_emoji(self):
        self.assertTrue(aligns("师：今天见", "[表情]今天见"))
