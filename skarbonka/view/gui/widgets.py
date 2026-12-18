"""Własne widgety widoku graficznego."""
from __future__ import annotations

from PySide6.QtCore import (
    QEasingCurve, QPropertyAnimation, Qt, QTimer,
    QVariantAnimation, Signal,
)
from PySide6.QtWidgets import (
    QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QProgressBar, QPushButton,
    QSizePolicy, QVBoxLayout, QWidget,
)

from ...model.money import format_amount, format_money


def set_cls(widget: QWidget, name: str) -> QWidget:
    """Odpowiednik klasy CSS: selektor ``[cls="..."]`` w arkuszu stylów."""
    widget.setProperty("cls", name)
    return widget


def set_prop(widget: QWidget, name: str, value) -> None:
    """Zmienia właściwość używaną w QSS i odświeża styl tylko tego widgetu."""
    if widget.property(name) == value:
        return
    widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def label(text: str = "", cls: str | None = None, wrap: bool = False) -> QLabel:
    lbl = QLabel(text)
    if cls:
        set_cls(lbl, cls)
    lbl.setWordWrap(wrap)
    return lbl


def button(text: str, role: str | None = None, tooltip: str = "") -> QPushButton:
    btn = QPushButton(text)
    if role:
        btn.setProperty("role", role)
    if tooltip:
        btn.setToolTip(tooltip)
    btn.setCursor(Qt.PointingHandCursor)
    return btn


class Card(QFrame):
    """Zaokrąglony panel z tytułem."""

    def __init__(self, title: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        set_cls(self, "card")
        self.layout_ = QVBoxLayout(self)
        self.layout_.setContentsMargins(16, 14, 16, 14)
        self.layout_.setSpacing(8)
        self.title = label(title, "sectionTitle")
        if title:
            self.layout_.addWidget(self.title)

    def add(self, widget: QWidget, stretch: int = 0) -> QWidget:
        self.layout_.addWidget(widget, stretch)
        return widget


class StatCard(Card):
    """Karta z dużą kwotą. Zmiana wartości jest animowana (licznik)."""

    def __init__(self, title: str, color_key: str, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.color_key = color_key
        self.title_lbl = self.add(label(title.upper(), "cardTitle"))
        self.value_lbl = self.add(label("0,00 zł", "bigValue"))
        self.caption = self.add(label("", "caption"))
        self.value = 0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(600)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(lambda v: self._show(int(v)))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_color(self, color: str) -> None:
        self.value_lbl.setStyleSheet(f"color: {color};")

    def set_value(self, cents: int, animate: bool) -> None:
        if cents == self.value and self._anim.state() != QVariantAnimation.Running:
            return
        start = self.value
        self.value = cents
        if animate:
            self._anim.stop()
            self._anim.setStartValue(start)
            self._anim.setEndValue(cents)
            self._anim.start()
        else:
            self._show(cents)

    def _show(self, cents: int) -> None:
        self.value_lbl.setText(format_money(cents))


class Toast(QLabel):
    """Nieblokujące powiadomienie w prawym dolnym rogu okna (pojawia się i znika)."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("toast")
        self.setWordWrap(True)
        self.setMaximumWidth(380)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.effect)
        self.effect.setOpacity(0)
        self.hide()
        self._timer = QTimer(self, singleShot=True)
        self._timer.timeout.connect(self._fade_out)
        self._anim = QPropertyAnimation(self.effect, b"opacity", self)

    def show_message(self, text: str, title: str = "", severity: str = "info",
                     timeout_ms: int = 3500) -> None:
        html = f"<b>{title}</b><br>{text}" if title else text
        self.setText(html.replace("\n", "<br>"))
        set_prop(self, "severity", severity)
        self.adjustSize()
        self._place()
        self.show()
        self.raise_()
        self._anim.stop()
        self._anim.setDuration(180)
        self._anim.setStartValue(self.effect.opacity())
        self._anim.setEndValue(1.0)
        self._anim.start()
        self._timer.start(timeout_ms)

    def _place(self) -> None:
        parent = self.parentWidget()
        margin = 20
        self.move(parent.width() - self.width() - margin,
                  parent.height() - self.height() - margin)

    def _fade_out(self) -> None:
        self._anim.stop()
        self._anim.setDuration(400)
        self._anim.setStartValue(self.effect.opacity())
        self._anim.setEndValue(0.0)
        self._anim.start()


LEVELS = {"ok": ("✓", "w normie"), "warn": ("!", "blisko limitu"),
          "over": ("✗", "przekroczony")}


class BudgetRow(QFrame):
    """Wiersz budżetu jednej kategorii. Aktualizowany niezależnie od pozostałych."""

    edit_requested = Signal(int)
    remove_requested = Signal(int)

    def __init__(self, category_id: int, name: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        set_cls(self, "card")
        self.category_id = category_id
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Enter lub dwuklik: ustaw limit · Delete: usuń limit")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 10, 16, 10)
        lay.setSpacing(16)
        self.name = label(name)
        self.name.setMinimumWidth(170)
        self.name.setStyleSheet("font-weight: 700; font-size: 15px;")
        lay.addWidget(self.name)
        mid = QVBoxLayout()
        mid.setSpacing(4)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setFixedHeight(12)
        self.detail = label("", "caption")
        mid.addWidget(self.bar)
        mid.addWidget(self.detail)
        lay.addLayout(mid, 1)
        self.status = label("")
        self.status.setMinimumWidth(170)
        self.status.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lay.addWidget(self.status)
        self.edit_btn = button("Ustaw limit", "ghost")
        self.edit_btn.setFocusPolicy(Qt.NoFocus)
        self.edit_btn.clicked.connect(lambda: self.edit_requested.emit(self.category_id))
        lay.addWidget(self.edit_btn)
        self.spent = 0
        self.limit: int | None = None

    def set_values(self, spent: int, limit: int | None, level: str, colors: dict) -> None:
        self.spent, self.limit = spent, limit
        if limit is None:
            self.bar.setValue(0)
            self.bar.setEnabled(False)
            set_prop(self.bar, "level", "none")
            self.status.setText("brak limitu")
            self.status.setStyleSheet(f"color: {colors['muted']};")
            self.detail.setText(f"wydano {format_amount(spent)} zł w tym okresie")
            return
        self.bar.setEnabled(True)
        ratio = spent / limit if limit else 0
        self.bar.setValue(min(1000, int(ratio * 1000)))
        set_prop(self.bar, "level", level)
        symbol, word = LEVELS[level]
        color = colors[{"ok": "success", "warn": "warning", "over": "error"}[level]]
        self.status.setText(f"<b>{ratio * 100:.0f}%</b>  {symbol} {word}")
        self.status.setStyleSheet(f"color: {color};")
        remaining = limit - spent
        rest = (f"zostało {format_amount(remaining)} zł" if remaining >= 0
                else f"ponad limit o {format_amount(-remaining)} zł")
        self.detail.setText(f"{format_amount(spent)} / {format_amount(limit)} zł  ·  {rest}")

    def mouseDoubleClickEvent(self, event) -> None:
        self.edit_requested.emit(self.category_id)

    def mousePressEvent(self, event) -> None:
        self.setFocus()
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.edit_requested.emit(self.category_id)
        elif event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            self.remove_requested.emit(self.category_id)
        elif event.key() == Qt.Key_Down:
            self.focusNextChild()
        elif event.key() == Qt.Key_Up:
            self.focusPreviousChild()
        else:
            super().keyPressEvent(event)

    def focusInEvent(self, event) -> None:
        super().focusInEvent(event)
        parent = self.parentWidget()
        while parent is not None and not hasattr(parent, "ensureWidgetVisible"):
            parent = parent.parentWidget()
        if parent is not None:
            parent.ensureWidgetVisible(self)
