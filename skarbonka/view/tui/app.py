"""Widok tekstowy (TUI) zbudowany na bibliotece Textual."""
from __future__ import annotations

from typing import Iterable

from textual import on
from textual.app import App, ComposeResult, SystemCommand
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.content import Content
from textual.screen import Screen
from textual.theme import Theme
from textual.widgets import ContentSwitcher, Footer, Header, Label, OptionList
from textual.widgets.option_list import Option

from ...controller import AppController
from ...model.entities import Kind
from ...model.events import Event, PeriodChanged, SettingsChanged
from .panes import (
    BudgetsPane, CurrencyPane, DashboardPane, SettingsPane, StatsPane, TransactionsPane,
)
from ..common import SECTIONS as COMMON_SECTIONS, UI_SECTION
from .panes.base import Pane
from .screens import ConfirmScreen, HelpScreen, SplashScreen, TransactionForm

PANE_CLASSES: dict[str, type[Pane]] = {
    "dashboard": DashboardPane, "transactions": TransactionsPane, "budgets": BudgetsPane,
    "stats": StatsPane, "currency": CurrencyPane, "settings": SettingsPane,
}
SECTIONS: list[tuple[str, str, type[Pane]]] = [
    (key, f"{symbol}  {name}", PANE_CLASSES[key]) for key, name, symbol in COMMON_SECTIONS
]

THEMES = [
    Theme(name="skarbonka", primary="#F9A826", secondary="#FF9EB5", accent="#4DD0E1",
          success="#5FD068", warning="#FFB020", error="#FF5C70", foreground="#E8E6E3",
          background="#13151D", surface="#1B1E29", panel="#262A3A", dark=True),
    Theme(name="skarbonka-kontrast", primary="#FFFF00", secondary="#00FFFF", accent="#00FFFF",
          success="#00FF00", warning="#FFAA00", error="#FF4040", foreground="#FFFFFF",
          background="#000000", surface="#000000", panel="#303030", dark=True),
]


class SkarbonkaApp(App):
    TITLE = "Skarbonka"
    CSS_PATH = "theme.tcss"
    ENABLE_COMMAND_PALETTE = True

    BINDINGS = [
        Binding("a", "add('expense')", "Wydatek", key_display="a"),
        Binding("i", "add('income')", "Przychód", key_display="i"),
        Binding("ctrl+z", "undo", "Cofnij", key_display="^z"),
        Binding("left_square_bracket", "period(-1)", "Poprz. mies.", key_display="["),
        Binding("right_square_bracket", "period(1)", "Nast. mies.", key_display="]"),
        Binding("0", "period_reset", "Bieżący", show=False),
        Binding("f1,question_mark", "help", "Pomoc", key_display="F1"),
        Binding("escape", "focus_menu", "Menu", show=False),
        Binding("ctrl+q", "quit", "Wyjście", key_display="^q", priority=True),
        Binding("f12", "switch_mode", "Tryb graficzny", key_display="F12", priority=True),
        Binding("ctrl+p", "command_palette", "Polecenia", key_display="^p", priority=True,
                tooltip="Paleta poleceń"),
        *[Binding(str(n), f"goto('{key}')", label, show=False)
          for n, (key, label, _) in enumerate(SECTIONS, start=1)],
    ]

    def __init__(self, ctrl: AppController, splash: bool | None = None,
                 can_switch: bool = True) -> None:
        super().__init__()
        self.ctrl = ctrl
        self.splash = ctrl.settings.show_splash if splash is None else splash
        self.can_switch = can_switch
        for theme in THEMES:
            self.register_theme(theme)
        self._unsubscribe = ctrl.bus.subscribe(self._on_model_event)

    # ----------------------------------------------------------------- UI
    def format_title(self, title: str, sub_title: str) -> Content:
        if not sub_title:
            return Content(title)
        return Content.assemble(title, (" · ", "dim"), (sub_title, "dim"))

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True, icon="🐷")
        with Horizontal(id="body"):
            with Vertical(id="sidebar"):
                yield OptionList(*[Option(f"{label}", id=key) for key, label, _ in SECTIONS],
                                 id="menu")
                yield Label("", id="period-box")
                yield Label("a wydatek  i przychód\n[ ] miesiąc  F1 pomoc", id="sidebar-hint")
            with ContentSwitcher(initial="dashboard", id="content"):
                for key, _, cls in SECTIONS:
                    yield cls(id=key)
        yield Footer()

    def on_mount(self) -> None:
        self.theme = self.ctrl.settings.theme if self.ctrl.settings.theme in \
            self.available_themes else "skarbonka"
        self.theme_changed_signal.subscribe(self, self._theme_changed)
        self._update_period()
        menu = self.query_one("#menu", OptionList)
        section = self.ctrl.ui_state.get(UI_SECTION, "dashboard")
        self._show(section if section in PANE_CLASSES else "dashboard")
        menu.focus()
        if self.splash:
            self.push_screen(SplashScreen(animate=self.ctrl.settings.animations))
        self.query_one(CurrencyPane).fetch_quietly()

    def on_unmount(self) -> None:
        self._unsubscribe()

    # ---------------------------------------------------- zdarzenia modelu
    def _on_model_event(self, event: Event) -> None:
        """Rozsyła zdarzenie do sekcji; każda sama decyduje, co przerysować."""
        if not self.is_running:
            return
        if isinstance(event, PeriodChanged):
            self._update_period()
        if isinstance(event, SettingsChanged) and "theme" in event.keys:
            if self.theme != self.ctrl.settings.theme:
                self.theme = self.ctrl.settings.theme
        if isinstance(event, SettingsChanged) and "month_start_day" in event.keys:
            self._update_period()
        for pane in self.query(Pane):
            pane.on_model_event(event)

    def _theme_changed(self, theme: Theme) -> None:
        # zmiana z palety poleceń też trafia do ustawień
        self.ctrl.update_settings(theme=theme.name)

    def _update_period(self) -> None:
        p = self.ctrl.period()
        self.sub_title = p.label
        marker = "" if self.ctrl.period_offset == 0 else "  (0: bieżący)"
        self.query_one("#period-box", Label).update(f"◀ [  {p.label}  ] ▶{marker}")

    # ----------------------------------------------------------- nawigacja
    @property
    def current_pane(self) -> Pane:
        switcher = self.query_one("#content", ContentSwitcher)
        return self.query_one(f"#{switcher.current}", Pane)

    @on(OptionList.OptionHighlighted, "#menu")
    def _menu_highlighted(self, event: OptionList.OptionHighlighted) -> None:
        self._show(event.option.id)

    @on(OptionList.OptionSelected, "#menu")
    def _menu_selected(self, event: OptionList.OptionSelected) -> None:
        self._show(event.option.id)
        self.current_pane.focus_default()

    def _show(self, key: str) -> None:
        switcher = self.query_one("#content", ContentSwitcher)
        if switcher.current != key:
            switcher.current = key
            pane = self.current_pane
            pane.on_activated()
        self.ctrl.ui_state[UI_SECTION] = key
        self.query_one("#menu", OptionList).highlighted = \
            [k for k, _, _ in SECTIONS].index(key)

    def action_goto(self, key: str) -> None:
        self._show(key)
        self.current_pane.focus_default()

    def action_focus_menu(self) -> None:
        self.query_one("#menu", OptionList).focus()

    def on_key(self, event) -> None:
        # strzałka w prawo z menu przechodzi do zawartości sekcji
        if event.key == "right" and self.focused is self.query_one("#menu"):
            self.current_pane.focus_default()
            event.stop()

    # ----------------------------------------------------------- akcje
    def action_add(self, kind: str) -> None:
        self.open_transaction_form(None, Kind(kind))

    def open_transaction_form(self, tx_id: int | None, kind: Kind = Kind.EXPENSE) -> None:
        def done(saved_id: int | None) -> None:
            if saved_id is None:
                return
            tx = self.ctrl.get_transaction(saved_id)
            self.notify(f"{tx.kind.label}: {self.ctrl.fmt_money(tx.amount_cents, tx.currency)}"
                        f"  (Ctrl+Z cofa)", title="Zapisano" if tx_id else "Dodano")
            self._budget_warning(tx.category_id, tx.kind)

        self.push_screen(TransactionForm(self.ctrl, tx_id, kind), done)

    def _budget_warning(self, category_id: int, kind: Kind) -> None:
        if kind is not Kind.EXPENSE:
            return
        warning = self.ctrl.budget_warning(category_id)
        if warning:
            level, text = warning
            self.notify(text, title="✗ Budżet" if level == "over" else "! Budżet",
                        severity="error" if level == "over" else "warning")

    def action_switch_mode(self) -> None:
        """Zamyka widok tekstowy i prosi o uruchomienie graficznego (ten sam kontroler)."""
        if not self.can_switch:
            self.notify("Tryb graficzny jest niedostępny (brak środowiska graficznego "
                        "lub biblioteki PySide6).", title="Tryb graficzny", severity="warning")
            return
        self.exit("gui")

    def delete_transaction(self, tx_id: int) -> None:
        tx = self.ctrl.get_transaction(tx_id)
        if tx is None:
            return
        row = self.ctrl.row(tx)

        def run(ok: bool | None) -> None:
            if ok:
                self.ctrl.delete_transaction(tx_id)
                self.notify("Usunięto transakcję (Ctrl+Z cofa)", title="Usunięto")

        if self.ctrl.settings.confirm_delete:
            self.push_screen(ConfirmScreen(
                "Usunąć transakcję?",
                f"{row.date_text}  {row.category_text}\n{row.note}  {row.amount_text}",
                "Usuń"), run)
        else:
            run(True)

    def action_undo(self) -> None:
        label = self.ctrl.undo()
        if label:
            self.notify(f"Cofnięto {label}", title="Cofnij")
        else:
            self.notify("Nie ma nic do cofnięcia", severity="warning")

    def action_period(self, delta: int) -> None:
        self.ctrl.shift_period(delta)

    def action_period_reset(self) -> None:
        self.ctrl.reset_period()

    def action_help(self) -> None:
        self.push_screen(HelpScreen())

    # ------------------------------------------------------ paleta poleceń
    def get_system_commands(self, screen: Screen) -> Iterable[SystemCommand]:
        yield SystemCommand("Dodaj wydatek", "Nowa transakcja wydatku [a]",
                            lambda: self.action_add("expense"))
        yield SystemCommand("Dodaj przychód", "Nowa transakcja przychodu [i]",
                            lambda: self.action_add("income"))
        yield SystemCommand("Cofnij", "Cofnij ostatnią zmianę [Ctrl+Z]", self.action_undo)
        for n, (key, label, _) in enumerate(SECTIONS, start=1):
            yield SystemCommand(f"Przejdź: {label.split()[-1]}", f"Sekcja [{n}]",
                                lambda k=key: self.action_goto(k))
        yield SystemCommand("Poprzedni miesiąc", "[", lambda: self.action_period(-1))
        yield SystemCommand("Następny miesiąc", "]", lambda: self.action_period(1))
        yield SystemCommand("Pobierz kursy walut", "NBP, tabela A",
                            lambda: self.query_one(CurrencyPane).action_refresh_rates())
        yield SystemCommand("Eksport CSV", "Zapisz transakcje do pliku CSV",
                            lambda: self._export("csv"))
        yield SystemCommand("Kopia zapasowa JSON", "Zapisz wszystkie dane",
                            lambda: self._export("json"))
        yield SystemCommand("Pomoc", "Skróty klawiszowe [F1]", self.action_help)
        yield SystemCommand("Przełącz na tryb graficzny", "Okno PySide6 z tymi samymi danymi [F12]",
                            self.action_switch_mode)
        yield from super().get_system_commands(screen)

    def _export(self, fmt: str) -> None:
        path, n = self.ctrl.export_data(fmt)
        self.notify(f"Zapisano {n} transakcji do\n{path}", title="Eksport", timeout=8)
