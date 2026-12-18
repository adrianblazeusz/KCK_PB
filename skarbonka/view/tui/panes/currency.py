"""Kursy walut NBP i kalkulator walutowy. Pobieranie odbywa się w osobnym wątku."""
from __future__ import annotations

from rich.text import Text
from textual import on, work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, DataTable, Input, Label, LoadingIndicator, Select

from ....model.entities import Rate
from ....model.events import Event, RatesUpdated
from ....model.money import format_money
from .base import Pane


class CurrencyPane(Pane):
    TITLE = "Waluty"

    BINDINGS = [Binding("r", "refresh_rates", "Pobierz kursy"),
                Binding("w", "swap", "Zamień waluty")]

    def compose(self) -> ComposeResult:
        with Horizontal(id="rate-status-row"):
            yield Label("", id="rate-status")
            yield LoadingIndicator(id="rate-loading")
            yield Button("⟳ Pobierz kursy [r]", id="fetch", compact=True)
        with Vertical(classes="panel", id="converter"):
            yield Label("Kalkulator walutowy", classes="panel-title")
            with Horizontal(classes="converter-row"):
                yield Input("100", placeholder="kwota", id="conv-amount")
                codes = [(c, c) for c in self.ctrl.currency_codes()]
                yield Select(codes, value="EUR", allow_blank=False, id="conv-from")
                yield Button("⇄", id="swap", compact=True, tooltip="Zamień waluty [w]")
                yield Select(codes, value="PLN", allow_blank=False, id="conv-to")
            yield Label("", id="conv-result")
        with Vertical(classes="panel grow"):
            yield Label("Średnie kursy NBP (tabela A)", classes="panel-title")
            yield DataTable(id="rates", cursor_type="row", zebra_stripes=True)

    def on_mount(self) -> None:
        table = self.query_one("#rates", DataTable)
        table.add_column("Kod", key="code")
        table.add_column("Waluta", key="name")
        table.add_column("Kurs [PLN]", key="mid")
        table.add_column("Zmiana", key="chg")
        self.query_one("#rate-loading").display = False
        super().on_mount()

    def refresh_all(self) -> None:
        table = self.query_one("#rates", DataTable)
        table.clear()
        for r in self.ctrl.rates():
            table.add_row(*self._cells(r), key=r.code)
        self._fill_currency_selects()
        self._update_status(online=None)
        self._convert()

    def _fill_currency_selects(self) -> None:
        codes = self.ctrl.currency_codes()
        for sel_id, default in (("#conv-from", "EUR"), ("#conv-to", "PLN")):
            sel = self.query_one(sel_id, Select)
            old = sel.value
            sel.set_options([(c, c) for c in codes])
            sel.value = old if old in codes else (default if default in codes else codes[0])

    def _cells(self, r: Rate) -> tuple:
        chg = r.change_pct
        if chg is None:
            change = Text("brak", style="dim", justify="right")
        else:
            color = self.color("success" if chg > 0 else "error" if chg < 0 else "foreground")
            arrow = "▲" if chg > 0 else "▼" if chg < 0 else "="
            change = Text(f"{arrow} {chg:+.2f}%", style=color, justify="right")
        return (Text(r.code, style="bold"), r.name,
                Text(f"{r.mid:.4f}", justify="right"), change)

    def _update_status(self, online: bool | None, error: str = "") -> None:
        rates = self.ctrl.rates()
        t = Text()
        if self.ctrl.rates_are_fallback():
            t.append("! Kursy przybliżone (brak połączenia z NBP). ", self.color("warning"))
            t.append("Naciśnij r, aby pobrać aktualne.", "dim")
        else:
            date_ = rates[0].effective_date if rates else "?"
            if online is False:
                t.append("! Offline: ", f"bold {self.color('warning')}")
                t.append(f"pokazuję zapisane kursy z dnia {date_}. ")
            else:
                t.append("✓ ", self.color("success"))
                t.append(f"Kursy NBP z dnia {date_}")
        if error:
            t.append(f"  ({error})", "dim")
        self.query_one("#rate-status", Label).update(t)

    # ------------------------------------------------------ pobieranie
    quiet = False

    def fetch_quietly(self) -> None:
        """Pobranie w tle przy starcie: bez komunikatów, gdy nie ma sieci."""
        self.quiet = True
        self.action_refresh_rates()

    def action_refresh_rates(self) -> None:
        self.query_one("#rate-loading").display = True
        self.query_one("#fetch", Button).disabled = True
        self._download()

    @work(thread=True, exclusive=True, group="rates")
    def _download(self) -> None:
        try:
            rates = self.ctrl.download_rates()
        except Exception as exc:  # brak sieci, timeout, zła odpowiedź
            self.app.call_from_thread(self._download_failed, str(exc)[:60])
            return
        self.app.call_from_thread(self._download_done, rates)

    def _download_done(self, rates: list[Rate]) -> None:
        self.query_one("#rate-loading").display = False
        self.query_one("#fetch", Button).disabled = False
        self.ctrl.apply_rates(rates)  # -> zdarzenie RatesUpdated
        if not self.quiet:
            self.app.notify(f"Pobrano {len(rates)} kursów z NBP", title="Waluty")
        self.quiet = False

    def _download_failed(self, error: str) -> None:
        self.query_one("#rate-loading").display = False
        self.query_one("#fetch", Button).disabled = False
        self._update_status(online=False, error=error)
        if not self.quiet:
            self.app.notify("Nie udało się połączyć z NBP. Używam zapisanych kursów.",
                            title="Tryb offline", severity="warning")
        self.quiet = False

    def on_model_event(self, event: Event) -> None:
        if isinstance(event, RatesUpdated):
            # aktualizacja komórek istniejących walut, dopisanie nowych
            table = self.query_one("#rates", DataTable)
            for r in self.ctrl.rates():
                cells = self._cells(r)
                if r.code in [k.value for k in table.rows]:
                    for col, val in zip(("code", "name", "mid", "chg"), cells):
                        table.update_cell(r.code, col, val)
                else:
                    table.add_row(*cells, key=r.code)
            self._fill_currency_selects()
            self._update_status(online=event.online)
            self._convert()

    # ------------------------------------------------------ kalkulator
    @on(Input.Changed, "#conv-amount")
    @on(Select.Changed, "#conv-from")
    @on(Select.Changed, "#conv-to")
    def _convert(self) -> None:
        if not self.is_mounted:
            return
        src = self.query_one("#conv-from", Select).value
        dst = self.query_one("#conv-to", Select).value
        text = self.query_one("#conv-amount", Input).value
        result = self.query_one("#conv-result", Label)
        if src is Select.NULL or dst is Select.NULL:
            return
        try:
            cents = self.ctrl.convert(text, src, dst)
        except ValueError as exc:
            result.update(Text(f"✗ {exc}", style=self.color("error")))
            return
        out = Text()
        out.append(f"{text.strip()} {src} = ")
        out.append(format_money(cents, dst), f"bold {self.color('accent')}")
        result.update(out)

    @on(Button.Pressed, "#fetch")
    def _fetch_pressed(self) -> None:
        self.action_refresh_rates()

    @on(Button.Pressed, "#swap")
    def action_swap(self) -> None:
        a, b = self.query_one("#conv-from", Select), self.query_one("#conv-to", Select)
        a.value, b.value = b.value, a.value

    def focus_default(self) -> None:
        self.query_one("#conv-amount", Input).focus()
