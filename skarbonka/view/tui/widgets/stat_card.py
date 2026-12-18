"""Karta z dużą liczbą (widget Digits) i animowaną zmianą wartości."""
from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.reactive import reactive
from textual.widgets import Digits, Label


def digits_text(cents: float) -> str:
    value = round(cents) / 100
    txt = f"{abs(value):,.2f}".replace(",", " ")
    return ("-" if value < 0 else "") + txt


class StatCard(Vertical):
    DEFAULT_CSS = """
    StatCard { height: auto; border: round $panel-lighten-2; padding: 0 1; width: 1fr; }
    StatCard > .title { color: $text-muted; }
    StatCard > .caption { color: $text-muted; text-style: italic; }
    StatCard.income Digits { color: $success; }
    StatCard.expense Digits { color: $error; }
    StatCard.balance.-negative Digits { color: $error; }
    StatCard.balance Digits { color: $accent; }
    """

    value: reactive[float] = reactive(0.0, init=False)

    def __init__(self, title: str, caption: str = "", **kw) -> None:
        super().__init__(**kw)
        self.title = title
        self.caption = caption

    def compose(self) -> ComposeResult:
        yield Label(self.title, classes="title")
        yield Digits("0.00")
        yield Label(self.caption, classes="caption")

    def set_value(self, cents: int, animate: bool = True) -> None:
        if animate and self.is_mounted and self.app.ctrl.settings.animations:
            self.animate("value", float(cents), duration=0.6, easing="out_cubic")
        else:
            self.value = float(cents)

    def set_caption(self, text: str) -> None:
        self.query_one(".caption", Label).update(text)

    def watch_value(self, value: float) -> None:
        self.query_one(Digits).update(digits_text(value))
        self.set_class(value < 0, "-negative")
