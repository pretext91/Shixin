"""Check the expanded menu, since the closed control hides popup padding."""

import sys
import unittest
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QComboBox

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
from design import STYLE
from planner import MODES


class DropdownTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")
        cls.app.setStyleSheet(STYLE)

    def test_popup_fits_options_and_keyboard_selects(self):
        for choices in (
            ["群聊", "好友"],
            ["全部会话", "已选群聊", "已选好友", "尚未选择"],
            MODES,
        ):
            with self.subTest(choices=choices):
                combo = QComboBox()
                combo.addItems(choices)
                combo.resize(240, 38)
                combo.show()
                try:
                    combo.showPopup()
                    self.app.processEvents()
                    view = combo.view()
                    popup = view.window()
                    self.assertEqual(view.geometry(), popup.rect())
                    self.assertEqual(view.viewport().geometry().top(), 1)
                    self.assertEqual(
                        view.viewport().geometry().bottom(), view.height() - 2
                    )
                    selected = view.visualRect(view.model().index(0, 0))
                    self.assertEqual(selected.width(), view.viewport().width())
                    self.assertEqual(selected.top(), 0)
                    QTest.keyClick(view, Qt.Key_Down)
                    QTest.keyClick(view, Qt.Key_Return)
                    self.assertEqual(combo.currentText(), choices[1])
                finally:
                    combo.close()
