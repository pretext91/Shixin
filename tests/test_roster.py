import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
from PySide6.QtTest import QTest

from meadow import Key, Route
from receiver import QApplication, Window


class RosterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_resizing_and_cancel(self):
        with tempfile.TemporaryDirectory() as path:
            w = Window(Path(path))
            w.tick_timer.stop()
            try:
                w.directory = {
                    f"非常长的测试群名用于检查小尺寸窗口的布局{i}": 1 for i in range(10)
                }
                w.directory[next(iter(w.directory))] = 2
                for name in list(w.directory)[1:7]:
                    w.pick(name, "群聊")
                w.sources.show()
                QTest.qWait(70)
                w.sources.resize(825, 530)
                QTest.qWait(90)
                self.assertIsInstance(w.banner, Route)
                for view in [w.options, w.chosen]:
                    for i in range(view.count()):
                        row = view.itemWidget(view.item(i))
                        keys = row.findChildren(Key)
                        self.assertEqual(len(keys), 2)
                        for key in keys:
                            self.assertLessEqual(
                                key.mapTo(view.viewport(), key.rect().topRight()).x(),
                                view.viewport().width(),
                            )
                w.sources.reject()
                self.assertEqual(w.data.rules, {})
            finally:
                w.quit_bridge()
