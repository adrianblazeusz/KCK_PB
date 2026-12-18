"""Klasa bazowa stron (sekcji) widoku graficznego. Ta sama zasada co w TUI:
``refresh_all`` przeładowuje wszystko, ``on_model_event`` aktualizuje punktowo."""
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtWidgets import QVBoxLayout, QWidget

from ....controller import AppController
from ....model.events import Event
from .. import style

if TYPE_CHECKING:
    from ..app import MainWindow


class Page(QWidget):
    TITLE = ""
    SUBTITLE = ""

    def __init__(self, window: "MainWindow") -> None:
        super().__init__()
        self.setObjectName("page")
        self.window_ = window
        self.dirty = False
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(0, 0, 0, 0)
        self.root.setSpacing(14)

    @property
    def ctrl(self) -> AppController:
        return self.window_.ctrl

    @property
    def pal(self) -> style.Palette:
        return self.window_.pal

    @property
    def colors(self) -> dict:
        p = self.pal
        return {"success": p.success, "warning": p.warning, "error": p.error,
                "muted": p.muted, "text": p.text, "primary": p.primary}

    @property
    def is_active(self) -> bool:
        return self.window_.current_page() is self

    def refresh_all(self) -> None:
        """Pełne przeładowanie danych strony."""

    def on_model_event(self, event: Event) -> None:
        self.mark_dirty()

    def mark_dirty(self) -> None:
        if self.is_active:
            self.refresh_all()
        else:
            self.dirty = True

    def on_activated(self) -> None:
        if self.dirty:
            self.dirty = False
            self.refresh_all()

    def apply_palette(self) -> None:
        """Wywoływane po zmianie motywu (np. kolory wykresów)."""

    def focus_default(self) -> None:
        self.focusNextChild()

    def notify(self, text: str, title: str = "", severity: str = "info") -> None:
        self.window_.notify(text, title, severity)

    def money_color(self, cents: int) -> str:
        return self.pal.success if cents >= 0 else self.pal.error
