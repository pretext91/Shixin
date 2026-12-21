"""Shared drawing primitives for the desktop client."""

from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
)

INK = "#253749"
RED = "#b83b22"
GREEN = "#276953"
MUTED = "#666c62"
ICONS = {
    "today": "M3 10l9-7 9 7v11h-6v-7H9v7H3z",
    "calendar": "M3 5h18v16H3zM3 10h18M8 3v5M16 3v5",
    "inbox": "M3 13l3-8h12l3 8v6H3z M3 13h5l2 3h4l2-3h5",
    "list": "M10 6h11M10 12h11M10 18h11M2 6l2 2 3-4M2 12l2 2 3-4M2 18l2 2 3-4",
    "group": "M15 20v-2a5 4 0 00-5-4H7a5 4 0 00-5 4v2M12 7a3.5 3.5 0 11-7 0 3.5 3.5 0 017 0M16 4a3.5 3.5 0 010 7M18 14q4 1 4 6",
    "user": "M16 8a4 4 0 11-8 0 4 4 0 018 0M4 21a8 7 0 0116 0",
    "clock": "M22 12a10 10 0 11-20 0 10 10 0 0120 0M12 6v6l4 2",
    "plus": "M12 5v14M5 12h14",
    "refresh": "M20 11a8 8 0 00-14-5L3 9m0-6v6h6M4 13a8 8 0 0014 5l3-3m0 6v-6h-6",
    "check": "M3 12l6 6L21 5",
    "archive": "M3 5h18v4H3zM5 9v11h14V9M10 13h4",
    "folder": "M2 6h8l2 2h10v12H2z",
    "pause": "M8 5v14M16 5v14",
    "play": "M6 4l13 8-13 8z",
    "trash": "M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7M14 10v7",
    "copy": "M8 8h12v13H8zM4 16V3h12",
}


def svg(body, w, h, size):
    im = QPixmap(size[0] * 2, size[1] * 2)
    im.fill(Qt.transparent)
    painter = QPainter(im)
    QSvgRenderer(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">{body}</svg>'.encode()
    ).render(painter)
    painter.end()
    im.setDevicePixelRatio(2)
    return im


def icon(key, color=INK):
    return QIcon(
        svg(
            f'<path d="{ICONS[key]}" fill="none" stroke="{color}" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>',
            24,
            24,
            (20, 20),
        )
    )


def mark():
    return svg(
        """<rect x="1" y="1" width="42" height="42" rx="9" fill="#be4025"/>
<path d="M8 13L22 23L36 13M8 18v13h28V18M10 30l8-7m16 7-8-7" stroke="#fff9e8" stroke-width="2.7" fill="none" stroke-linejoin="round"/>
<path d="M18 11h8M21 7h2" stroke="#fff9e8" stroke-width="2.5"/>""",
        44,
        44,
        (40, 40),
    )


def letter():
    return svg(
        """<g transform="rotate(-10 99 60)" stroke="#274c3d" stroke-width="2" stroke-linejoin="round">
<path d="M42 37L91 8l49 29v56H42z" fill="#e3deca"/><rect x="53" y="18" width="76" height="60" fill="#fffdf5"/>
<path d="M63 31h36M63 39h50M63 47h24" stroke="#81988b"/><path d="M42 37l49 32 49-32v56H42z" fill="#f7f2df"/>
<path d="M42 93l40-30m58 30-40-30" fill="none"/></g>
<g fill="none" stroke="#bc4628" stroke-width="2" transform="rotate(9 141 42)">
<circle cx="145" cy="39" r="21"/><circle cx="145" cy="39" r="16" stroke-dasharray="2 3"/>
<path d="M135 39l7 7 13-15M166 33q10-5 21-2M166 39q10-5 21-2M166 45q10-5 21-2"/></g>
<path d="M8 60h22M19 67h14M25 75h9" stroke="#274c3d" stroke-width="2"/>""",
        200,
        110,
        (176, 97),
    )


def box(horizontal=False, pad=0, space=8, bg=""):
    w = QFrame()
    panel_layout = QHBoxLayout(w) if horizontal else QVBoxLayout(w)
    panel_layout.setSpacing(space)
    panel_layout.setContentsMargins(*((pad,) * 4 if isinstance(pad, int) else pad))
    if bg:
        w.setStyleSheet("QFrame#box{background:" + bg + ";}")
        w.setObjectName("box")
    if bg:
        w.setStyleSheet(tint(w.styleSheet()))
    return w, panel_layout


def label(text="", size=14, color=INK, bold=False, wrap=False):
    a = QLabel(text)
    a.setTextFormat(Qt.PlainText)
    a.setWordWrap(wrap)
    a.setStyleSheet(
        f"color:{color};font-size:{size}px;font-weight:{650 if bold else 400};background:transparent;"
    )
    a.setMinimumWidth(0)
    a.setSizePolicy(
        QSizePolicy.Ignored if wrap else QSizePolicy.Preferred, QSizePolicy.Preferred
    )
    a.setStyleSheet(tint(a.styleSheet()))
    return a


def button(text, fn, kind="", symbol=None):
    a = QPushButton(text)
    a.setObjectName(kind)
    a.setCursor(Qt.PointingHandCursor)
    if symbol:
        a.setIcon(icon(symbol, "white" if kind == "primary" else INK))
        a.setIconSize(QSize(18, 18))
    a.clicked.connect(lambda checked=False: fn())
    return a


def line(vertical=False):
    a = QFrame()
    a.setStyleSheet("background:#deded3;")
    if vertical:
        a.setFixedWidth(1)
    else:
        a.setFixedHeight(1)
    return a


STYLE = """
QWidget {font-family:'Microsoft YaHei UI','Microsoft YaHei','Segoe UI';font-size:14px;color:#253749;}
QMainWindow,QDialog {background:#fff9e6;}
QFrame {border:0;}
QCheckBox {spacing:10px;color:#253749;font-size:14px;font-weight:bold;}
QCheckBox::indicator {width:16px;height:16px;background:#fffdf6;border:2px solid #253749;}
QCheckBox::indicator:checked {background:#276953;border-color:#276953;image:url(__TICK__);}
QCheckBox::indicator:hover {border-color:#cc4737;}
QCheckBox:focus {color:#225741;}
QPushButton#plain {color:#253749;}

QPushButton {padding:8px 14px; background:#fff9e6;border:1px solid #253749;border-radius:0px;font-weight:500;}
QPushButton:hover {background:#efeee4;border-color:#89958a;}
QPushButton:pressed {background:#dcdccd;}
QPushButton:focus,QLineEdit:focus,QComboBox:focus {border:1px solid #578269;}
QPushButton:disabled {color:#8b8d83;background:#eeeee7;border-color:#e5e4dc;}
QPushButton#primary {background:#bf4434;color:white;border:1px solid #bf4434;font-weight:600;padding:9px 17px;}
QPushButton#primary:hover {background:#aa392d;}
QPushButton#primary:disabled {background:#acb8ad;border-color:#acb8ad;}
QPushButton#nav {text-align:left;background:transparent;border:none;padding:12px 14px;font-size:15px;}
QPushButton#nav:hover {background:#e9e6d9;}
QPushButton#nav:checked {background:#dadfce;color:#193f32;font-weight:bold;}
QPushButton#pick {padding:5px 11px;font-size:13px;background:transparent;border:1px solid #7c8778;}
QPushButton#pick:checked {background:#275542;color:white;border-color:#275542;}
QPushButton#plain {color:#35634f;border:0;background:transparent;padding:5px 8px;}
QPushButton#plain:hover {background:#e8eee4;}
QPushButton#danger {color:#aa3b27;background:transparent;border:0;padding:5px 8px;}
QPushButton#danger:hover {background:#f8e8dc;}
QLineEdit,QComboBox,QDateTimeEdit,QPlainTextEdit {background:#fffdf4;border:1px solid #9a967e;border-radius:0px;padding:8px 10px;selection-background-color:#345f4c;}
QComboBox {combobox-popup:0;padding:8px 26px 8px 10px; min-width:60px;}
QComboBox:hover {border-color:#859c8c;}
QComboBox::drop-down {subcontrol-origin:border;subcontrol-position:center right;width:24px;background:transparent;border:none;}
QComboBox::down-arrow {image:url(__CHEVRON__);width:12px;height:8px;}
QComboBox QAbstractItemView {background:#fff9e6;selection-background-color:#276953;selection-color:#fff9e6;border:1px solid #253749;outline:0;padding:0;margin:0;}
QComboBox QAbstractItemView::item {height:30px;padding:0 10px;border:0;}
QComboBox QAbstractItemView::item:selected {background:#276953;color:#fff9e6;}
QListWidget,QScrollArea,QScrollArea>QWidget>QWidget{background:transparent;border:0;outline:none;}
QListWidget::item {border:0;border-bottom:1px solid #e6e5dc;}
QListWidget::item:hover {background:#fff0bd;}
QListWidget::item:selected {background:#e7ecdf;border-left:3px solid #315b48;}
QScrollBar:vertical {background:transparent;width:8px;}
QScrollBar::handle:vertical {background:#c8c9bc;min-height:20px;border-radius:0px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
QToolTip {background:#fffdf4;color:#253749;padding:5px;}
"""

STYLE = STYLE.replace(
    "__TICK__", Path(__file__).with_name("tick.svg").as_posix()
).replace("__CHEVRON__", Path(__file__).with_name("chevron.svg").as_posix())

dark = False
colors = {
    "#fff9e6": "#1c2523",
    "#fffdf4": "#26332f",
    "#f1eee2": "#15201c",
    "#f7f5eb": "#25332e",
    "#253749": "#e1ebe4",
    "#276953": "#8dd2ac",
    "#666c62": "#b3c2b7",
    "#b83b22": "#ff9674",
    "#193f32": "#ddf5e4",
    "#dadfce": "#355046",
    "#e7ecdf": "#33483f",
    "#e7eddf": "#263d32",
    "#ebefe6": "#263b32",
    "#f7e7d8": "#49372e",
    "#895324": "#f5bc90",
    "#35634f": "#99dabb",
    "#aa3b27": "#ff987b",
    "#9a967e": "#465953",
    "#e6e5dc": "#3a4944",
    "#dadbd0": "#465952",
    "#efeee4": "#3d5147",
    "#e9e6d9": "#31483e",
    "#fff0bd": "#2b3731",
    "#e8eee4": "#3e5349",
    "#f8e8dc": "#653629",
    "#eeeee7": "#2c352f",
    "#dcdccd": "#42584d",
}


def tint(s, mode=None):
    if mode is None and not dark:
        return s
    for a, b in colors.items():
        s = s.replace(a, b) if mode is not False else s.replace(b, a)
    return s
