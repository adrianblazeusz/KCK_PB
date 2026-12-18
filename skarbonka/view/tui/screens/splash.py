"""Ekran powitalny z animacją ASCII. Dowolny klawisz lub kliknięcie go pomija."""
from __future__ import annotations

from textual import events
from textual.app import ComposeResult
from textual.containers import Center, Vertical
from textual.screen import ModalScreen
from textual.widgets import Static

from ..widgets.logo import COIN_ROWS, pig_frame, title_frame


class SplashScreen(ModalScreen[None]):
    DEFAULT_CSS = """
    SplashScreen { align: center middle; background: $background; }
    SplashScreen > Vertical { width: auto; height: auto; }
    SplashScreen Static { width: auto; }
    #splash-hint { color: $text-muted; text-style: italic; margin-top: 1; }
    #splash-sub { color: $text-muted; margin-top: 1; }
    """

    def __init__(self, animate: bool = True) -> None:
        super().__init__()
        self.animated = animate
        self.tick = 0

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Center(Static(pig_frame(None), id="splash-pig"))
            yield Center(Static(title_frame(0), id="splash-title"))
            yield Center(Static("Twój osobisty menedżer finansów", id="splash-sub"))
            yield Center(Static("Naciśnij dowolny klawisz, aby rozpocząć", id="splash-hint"))

    def on_mount(self) -> None:
        if self.animated:
            self.timer = self.set_interval(1 / 12, self._step)
        else:
            self.query_one("#splash-title", Static).update(title_frame(9))
            self.set_timer(1.2, self._close)

    def _step(self) -> None:
        """Klatki: moneta spada (0..4), błysk, odsłanianie liter, przelewanie kolorów."""
        t = self.tick
        pig = self.query_one("#splash-pig", Static)
        title = self.query_one("#splash-title", Static)
        if t < COIN_ROWS:
            pig.update(pig_frame(t))
        elif t < COIN_ROWS + 6:
            pig.update(pig_frame(None, sparkle=t % 2 == 1))
        else:
            pig.update(pig_frame(None))
        if t >= 3:
            title.update(title_frame(min(9, t - 2), shift=max(0, t - 12)))
        self.tick += 1
        if self.tick > 40:
            self._close()

    def _close(self) -> None:
        if self.is_current:
            self.dismiss()

    def on_key(self, event: events.Key) -> None:
        event.stop()
        self._close()

    def on_click(self) -> None:
        self._close()
