"""Animowany ekran powitalny: moneta wpada do świnki-skarbonki (QPainter)."""
from __future__ import annotations

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient,
)
from PySide6.QtWidgets import QWidget

from .style import Palette

DURATION_MS = 1900


class SplashWidget(QWidget):
    finished = Signal()

    def __init__(self, palette: Palette, animate: bool = True) -> None:
        super().__init__(None, Qt.SplashScreen | Qt.FramelessWindowHint)
        self.pal = palette
        self.animated = animate
        self.setFixedSize(520, 380)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.clock = QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.t = 1.0 if not animate else 0.0

    def start(self) -> None:
        screen = self.screen().availableGeometry()
        self.move(screen.center() - self.rect().center())
        self.show()
        self.clock.start()
        self.timer.start(16)

    def _tick(self) -> None:
        total = DURATION_MS if self.animated else 900
        self.t = min(1.0, self.clock.elapsed() / total) if self.animated else 1.0
        self.update()
        if self.clock.elapsed() >= total:
            self.timer.stop()
            self.close()
            self.finished.emit()

    def mousePressEvent(self, event) -> None:  # kliknięcie pomija ekran
        self.clock.restart()
        self.animated = False

    def keyPressEvent(self, event) -> None:
        self.mousePressEvent(event)

    # ------------------------------------------------------------------ rysunek
    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        pal = self.pal
        p.setPen(QPen(QColor(pal.border), 1))
        p.setBrush(QColor(pal.surface))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 22, 22)

        cx, cy = self.width() / 2, 175
        bounce = 0.0
        t = self.t
        if 0.55 < t < 0.75:  # świnka podskakuje, gdy moneta wpada
            k = (t - 0.55) / 0.2
            bounce = -10 * (1 - abs(2 * k - 1))
        self._pig(p, cx, cy + bounce)

        # moneta: spada od góry do szczeliny (t: 0.1 -> 0.6)
        if t < 0.62:
            k = max(0.0, min(1.0, (t - 0.1) / 0.5))
            y = 20 + (cy - 62 - 20) * (k * k)
            self._coin(p, cx, y)
        elif t < 0.9:
            p.setPen(QColor(pal.primary))
            p.setFont(QFont("Sans", 16, QFont.Bold))
            alpha = int(255 * (1 - (t - 0.62) / 0.28))
            c = QColor(pal.primary)
            c.setAlpha(alpha)
            p.setPen(c)
            p.drawText(QRectF(cx + 40, cy - 110 - 30 * (t - 0.62), 120, 30), "+1 zł")

        # tytuł z gradientem, wyłania się od lewej
        reveal = max(0.0, min(1.0, (t - 0.35) / 0.45))
        font = QFont("Sans", 34, QFont.Black)
        p.setFont(font)
        rect = QRectF(0, 270, self.width(), 50)
        grad = QLinearGradient(rect.left() + 120, 0, rect.right() - 120, 0)
        for stop, color in ((0, "#F9D423"), (0.35, "#FF8C42"), (0.7, "#E8508A"), (1, "#7B6CF6")):
            grad.setColorAt(stop, QColor(color))
        p.save()
        p.setClipRect(QRectF(0, rect.top(), self.width() * reveal, rect.height()))
        p.setPen(QPen(QBrush(grad), 1))
        p.drawText(rect, Qt.AlignCenter, "SKARBONKA")
        p.restore()
        p.setFont(QFont("Sans", 11))
        p.setPen(QColor(pal.muted))
        p.drawText(QRectF(0, 322, self.width(), 24), Qt.AlignCenter,
                   "Twój osobisty menedżer finansów")
        p.end()

    def _pig(self, p: QPainter, cx: float, cy: float) -> None:
        pink, dark = QColor("#FF9EB5"), QColor("#E2708F")
        p.setPen(QPen(dark, 3))
        # nogi
        p.setBrush(pink)
        for dx in (-60, -25, 25, 60):
            p.drawRoundedRect(QRectF(cx + dx - 11, cy + 38, 22, 34), 8, 8)
        # ucho
        ear = QPainterPath()
        ear.moveTo(cx - 55, cy - 50)
        ear.lineTo(cx - 30, cy - 85)
        ear.lineTo(cx - 15, cy - 55)
        p.drawPath(ear)
        # tułów
        body = QRadialGradient(QPointF(cx - 30, cy - 30), 130)
        body.setColorAt(0, QColor("#FFC4D3"))
        body.setColorAt(1, pink)
        p.setBrush(body)
        p.drawEllipse(QPointF(cx, cy), 105, 72)
        # ryjek
        p.setBrush(QColor("#FFB3C6"))
        p.drawEllipse(QPointF(cx + 100, cy + 5), 20, 26)
        p.setBrush(dark)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(cx + 96, cy - 3), 4, 6)
        p.drawEllipse(QPointF(cx + 104, cy + 13), 4, 6)
        # oko
        p.setBrush(QColor("#2A2230"))
        p.drawEllipse(QPointF(cx + 50, cy - 22), 7, 8)
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QPointF(cx + 52, cy - 25), 2.5, 2.5)
        # szczelina na monety
        p.setBrush(QColor("#7A3550"))
        p.drawRoundedRect(QRectF(cx - 22, cy - 66, 44, 8), 4, 4)
        # ogonek
        p.setPen(QPen(dark, 3))
        p.setBrush(Qt.NoBrush)
        tail = QPainterPath()
        tail.moveTo(cx - 103, cy - 5)
        tail.cubicTo(cx - 130, cy - 30, cx - 130, cy + 10, cx - 115, cy - 10)
        p.drawPath(tail)

    def _coin(self, p: QPainter, cx: float, y: float) -> None:
        p.setPen(QPen(QColor("#C88A00"), 3))
        grad = QRadialGradient(QPointF(cx - 6, y - 6), 26)
        grad.setColorAt(0, QColor("#FFE680"))
        grad.setColorAt(1, QColor("#F9A826"))
        p.setBrush(grad)
        p.drawEllipse(QPointF(cx, y), 20, 20)
        p.setPen(QColor("#8A5A00"))
        p.setFont(QFont("Sans", 10, QFont.Bold))
        p.drawText(QRectF(cx - 20, y - 20, 40, 40), Qt.AlignCenter, "zł")
