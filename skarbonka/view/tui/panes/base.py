"""Klasa bazowa sekcji (paneli) widoku tekstowego."""
from __future__ import annotations

from typing import TYPE_CHECKING

from rich.text import Text
from textual.containers import Vertical

from ....controller import AppController, TxRow
from ....model.entities import Kind
from ....model.events import Event

if TYPE_CHECKING:
    from ..app import SkarbonkaApp


class Pane(Vertical):
    """Sekcja aplikacji. Otrzymuje zdarzenia modelu i sama decyduje, co odświeżyć.

    ``refresh_all`` przebudowuje całą zawartość (start, import, zmiana okresu);
    ``on_model_event`` aktualizuje tylko dotknięte elementy.
    """

    TITLE = ""
    dirty = False

    @property
    def ctrl(self) -> AppController:
        return self.app.ctrl  # type: ignore[attr-defined]

    @property
    def skarbonka(self) -> "SkarbonkaApp":
        return self.app  # type: ignore[return-value]

    @property
    def is_active(self) -> bool:
        return self.display and self.parent is not None and \
            getattr(self.parent, "current", None) == self.id

    def on_mount(self) -> None:
        self.refresh_all()

    def refresh_all(self) -> None:
        """Pełne przeładowanie danych sekcji."""

    def on_model_event(self, event: Event) -> None:
        """Domyślnie: oznacz do odświeżenia przy następnym pokazaniu."""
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

    def focus_default(self) -> None:
        for w in self.query("*"):
            if w.focusable:
                w.focus()
                return

    # --------------------------------------------------- wspólne formatowanie
    def color(self, name: str) -> str:
        return self.app.theme_variables.get(name, "white")

    def amount_text(self, row: TxRow) -> Text:
        income = row.kind is Kind.INCOME
        style = self.color("success" if income else "error")
        return Text(f"{'▲' if income else '▼'} {row.amount_text}", style=style,
                    justify="right")

    def money_text(self, cents: int, signed: bool = True) -> Text:
        style = self.color("success" if cents >= 0 else "error")
        return Text(self.ctrl.fmt_money(cents, signed=signed), style=style, justify="right")
