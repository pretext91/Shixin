"""Pixel post route. All illustrations are drawn locally on the Qt pixel grid."""

from datetime import datetime
from math import sin
from time import monotonic

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap
from PySide6.QtWidgets import QPushButton, QWidget

INK = "#253749"
PAPER = "#fff9e6"
GREEN = "#276953"
RED = "#db5140"
POST = [
    "  kkkkkkkkkkk",
    " krrrrrrrrrrrk",
    "kppppprrrkrrrdk",
    "krkkkkkkrkrdddk",
    "krddddddrkrdddk",
    "krrrrrrrrkrdddk",
    "krrrrrrrrkrdddk",
    "kkkkkkkkkkkkkkk",
] + ["      kbtk"] * 7
BIRD = ["    kkk", "   kwwwk", "   kwkwky", "  kwwwwky", "kkwggwwk", " kkkkkk"]
PALETTE = dict(
    k=INK,
    r=RED,
    d="#a43134",
    b="#c3875a",
    p="#ff9673",
    t="#965535",
    w=PAPER,
    y="#f1ac26",
    g="#acbfd1",
)


def sprite(p, x, y, rows, n=4, pal=PALETTE):
    for j, row in enumerate(rows):
        for i, k in enumerate(row):
            if k in pal:
                p.fillRect(x + i * n, y + j * n, n, n, QColor(pal[k]))


def mailbox():
    im = QPixmap(64, 64)
    im.fill(Qt.transparent)
    p = QPainter(im)
    sprite(p, 2, 2, POST, 4)
    p.end()
    return im


def phase(hour):
    if 7 <= hour < 19:
        return "day"
    if hour in (6, 19):
        return "sunset"
    return "night"


SKY = {
    "day": ("#a4daf0", "#fffcee", "#d6eff6", "#72b499", "#b7d984", "#76b465"),
    "sunset": ("#ffbd92", "#fff4cd", "#ffdfac", "#9782a1", "#d8ac68", "#aa7848"),
    "night": ("#25345c", "#52618a", "#435276", "#354875", "#396368", "#2b495c"),
}


class Route(QWidget):
    def __init__(self, parent=None, *, title="拾信", caption="SHIXIN", height=116):
        super().__init__(parent)
        self.title, self.caption = title, caption
        self.setFixedHeight(height)
        self.clock = phase(datetime.now().hour)
        self.state = "starting"
        self.until = 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.motion)
        self.setAccessibleName(title)

    def sync(self, state):
        clock = phase(datetime.now().hour)
        if (state, clock) != (self.state, self.clock):
            self.state, self.clock = state, clock
            if state == "paused":
                self.until = 0
            self.motion()

    def deliver(self):
        self.until = monotonic() + 4
        self.motion()

    def motion(self):
        if not self.isVisible():
            self.timer.stop()
            return
        if monotonic() < self.until:
            self.timer.start(80)
        else:
            self.timer.stop()
        self.update()

    def hideEvent(self, event):
        self.timer.stop()

    def showEvent(self, event):
        self.motion()

    def paintEvent(self, event):
        p = QPainter(self)
        scale = self.height() / 116
        p.scale(scale, scale)
        w = round(self.width() / scale) + int(scale < 1)
        sky, cloud, shade, far, near, grass = SKY[self.clock]
        night = self.clock == "night"

        def rect(x, y, b, h, c):
            p.fillRect(x, y, b, h, QColor(c))

        rect(0, 0, w, 116, sky)
        for x, y in [
            (max(133, len(self.title) * 33 + 65), 31),
            (w // 2 - 16, 9),
            (w - 82, 28),
        ]:
            sprite(
                p,
                x,
                y,
                ["    ww", "   wwww", " wwwwwwww", "wwwwwwwwwww", "  bbbbbbbb"],
                5,
                {"w": cloud, "b": shade},
            )
        if night:
            sprite(p, w - 195, 9, ["  yy", " yyy", " yyy", " yyyy", "  yyyy"], 4)
            for k in range(17):
                rect(10 + (k * 137) % w, 4 + (k * 19) % 47, 2, 2, PAPER)
        for k in range((w + 3) // 4):
            x = k * 4
            h = round(4 + sin(k * 0.13) * 2 + sin(k * 0.06) * 3)
            rect(x, 76 - h * 4, 4, 40 + h * 4, far)
            h = round(3 + sin(k * 0.092 + 2) * 3)
            rect(x, 88 - h * 4, 4, 28 + h * 4, near)
            rect(x, 104 + (k % 4 == 1) * 4, 4, 12, grass)
        for x in [10, *range(145, w - 167, 64), w - 53, w - 22]:
            sprite(
                p,
                x,
                86,
                [" w ", "wyw", " w ", " g "],
                4,
                dict(w=PAPER, y="#ffb63f", g=GREEN),
            )
        x = w - 156
        sprite(p, x, 42, POST, 5)
        if self.state == "paused":
            sprite(p, x + 19, 22, ["   kkkk", "  kwwwwk", " kwkkwwky", "kkkkkkkk"], 5)
            sprite(
                p,
                x + 70,
                13,
                ["kkkk", "  k", " k", "kkkk"],
                3,
                {"k": PAPER if night else INK},
            )
        else:
            t = max(0, self.until - monotonic())
            dx = int(126 * max(0, t - 2.6) / 1.4)
            y = 12 - round(min(1, dx / 15) * 7 + sin(dx * 0.14) * 4)
            sprite(p, x + 15 - dx, y, BIRD, 5)
            if dx:
                wing = (
                    ["kk", "kwkk", " kwwk", "  kggk", "   kk"]
                    if int(t * 6) % 2
                    else ["   kk", "  kggk", " kwwk", "kwkk", "kk"]
                )
                sprite(p, x + 10 - dx, y + (0 if int(t * 6) % 2 else 16), wing, 4)
            if t:
                sprite(
                    p,
                    x + 54 - dx,
                    y + 18,
                    [
                        "kkkkkkkkk",
                        "krwwwwwrk",
                        "kwrwwwrwk",
                        "kwwrrrwwk",
                        "kwwwwwwwk",
                        "kkkkkkkkk",
                    ],
                    3,
                )
            if self.state in ("unavailable", "partial"):
                sprite(p, x + 74, 10, ["rr", "rr", "rr", "  ", "rr"], 4)
        if not night and self.until <= monotonic():
            sprite(p, w // 2 + 18, 42, ["k   k", " k k ", "  k  "], 3)
        rect(0, 113, w, 3, INK)
        for text, x, y, size, name in [
            (self.title, 25, 30, 31, "SimHei"),
            (self.caption, 28, 60, 13, "Consolas"),
        ]:
            f = QFont(name)
            f.setPixelSize(size)
            f.setBold(True)
            if size == 13:
                f.setLetterSpacing(QFont.AbsoluteSpacing, 2)
            p.setFont(f)
            for shift, c in [
                (2, INK if night else PAPER),
                (0, PAPER if night else INK),
            ]:
                p.setPen(QColor(c))
                p.drawText(
                    QRect(x + shift, y - 20 + shift, 310, 40),
                    Qt.AlignLeft | Qt.AlignVCenter,
                    text,
                )
        p.end()


class Key(QPushButton):
    def __init__(self, title, action, bg, width, *, compact=False):
        super().__init__(title)
        self.clicked.connect(lambda checked=False: action())
        self.bg = bg
        self.compact = compact
        self.setFixedSize(width, 30 if compact else 39)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover)

    def paintEvent(self, e):
        p = QPainter(self)
        rect = self.rect().adjusted(0, 0, -3, -3)
        if not self.isDown() and not self.isChecked():
            p.fillRect(rect.translated(3, 3), QColor(INK))
        else:
            rect.translate(3, 3)
        p.fillRect(rect, QColor(INK))
        tone = GREEN if self.isChecked() else self.bg
        fill = QColor(tone if self.isEnabled() else "#e3decb")
        if self.underMouse() and self.isEnabled():
            fill = fill.darker(108)
        p.fillRect(rect.adjusted(2, 2, -2, -2), fill)
        f = QFont("SimHei")
        f.setPixelSize(13 if self.compact else 15)
        f.setBold(True)
        p.setFont(f)
        p.setPen(
            QColor(
                "#686959"
                if not self.isEnabled()
                else "#ffffff"
                if tone in (RED, GREEN)
                else INK
            )
        )
        p.drawText(rect, Qt.AlignCenter, self.text())
        if self.hasFocus() and self.focusPolicy() != Qt.NoFocus:
            p.setBrush(Qt.NoBrush)
            p.drawRect(rect.adjusted(4, 4, -5, -5))
        p.end()


class Stitches(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(2)

    def paintEvent(self, e):
        p = QPainter(self)
        for x in range(0, self.width(), 8):
            p.fillRect(x, 0, 4, 2, QColor("#baa989"))
        p.end()


def envelope(selected):
    pix = QPixmap(30, 24)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    sprite(
        painter,
        0,
        2,
        [
            "kkkkkkkkkk",
            "krwwwwwwrk",
            "kwrwwwwrwk",
            "kwwrwwrwwk",
            "kwwwrrwwwk",
            "kwwwwwwwwk",
            "kkkkkkkkkk",
        ],
        3,
        dict(
            k=INK,
            r="#b54836" if selected else "#887d64",
            w="#ffdc7c" if selected else "#fffdf4",
        ),
    )
    painter.end()
    return pix
