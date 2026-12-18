"""Ustawienia: wygląd, preferencje, kategorie, konta, transakcje cykliczne, dane."""
from __future__ import annotations

from pathlib import Path

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Button, DataTable, Input, Label, Select, Switch

from ....controller import ValidationError
from ....controller.validation import DATE_FORMATS
from ....model.entities import Kind
from ....model.events import (
    AccountsChanged, CategoriesChanged, DataReloaded, Event, RecurringChanged,
    TransactionAdded, TransactionDeleted, TransactionUpdated,
)
from ..screens import ConfirmScreen, FieldSpec, FieldsScreen, FormSpec
from .base import Pane

THEME_NAMES = {
    "skarbonka": "Skarbonka (domyślny)", "skarbonka-kontrast": "Wysoki kontrast",
    "textual-dark": "Ciemny", "textual-light": "Jasny", "nord": "Nord",
    "gruvbox": "Gruvbox", "dracula": "Dracula", "tokyo-night": "Tokyo Night",
    "catppuccin-mocha": "Catppuccin", "solarized-light": "Solarized jasny",
    "monokai": "Monokai",
}


class SettingsPane(Pane):
    TITLE = "Ustawienia"

    def compose(self) -> ComposeResult:
        s = self.ctrl.settings
        with VerticalScroll(id="settings-scroll"):
            yield Label("Wygląd", classes="section-title")
            with Horizontal(classes="setting"):
                yield Label("Motyw kolorów", classes="setting-label")
                themes = dict(THEME_NAMES)
                themes.setdefault(s.theme, s.theme)  # motyw wybrany np. z palety poleceń
                yield Select([(v, k) for k, v in themes.items()], value=s.theme,
                             allow_blank=False, id="s-theme")
            with Horizontal(classes="setting"):
                yield Label("Animacje", classes="setting-label")
                yield Switch(s.animations, id="s-animations")
            with Horizontal(classes="setting"):
                yield Label("Ekran powitalny", classes="setting-label")
                yield Switch(s.show_splash, id="s-show_splash")

            yield Label("Preferencje", classes="section-title")
            with Horizontal(classes="setting"):
                yield Label("Domyślna waluta", classes="setting-label")
                yield Select([(c, c) for c in self.ctrl.currency_codes()],
                             value=s.default_currency, allow_blank=False,
                             id="s-default_currency")
            with Horizontal(classes="setting"):
                yield Label("Format daty", classes="setting-label")
                yield Select([(v, k) for k, v in DATE_FORMATS.items()], value=s.date_format,
                             allow_blank=False, id="s-date_format")
            with Horizontal(classes="setting"):
                yield Label("Miesiąc zaczyna się dnia", classes="setting-label")
                yield Input(str(s.month_start_day), id="s-month_start_day", type="integer",
                            classes="short", tooltip="np. dzień wypłaty (1-28)")
                yield Label("", classes="setting-error", id="err-month_start_day")
            with Horizontal(classes="setting"):
                yield Label("Ostrzegaj przy budżecie [%]", classes="setting-label")
                yield Input(str(s.budget_warn_pct), id="s-budget_warn_pct", type="integer",
                            classes="short")
                yield Label("", classes="setting-error", id="err-budget_warn_pct")
            with Horizontal(classes="setting"):
                yield Label("Pytaj przed usunięciem", classes="setting-label")
                yield Switch(s.confirm_delete, id="s-confirm_delete")

            yield Label("Kategorie", classes="section-title")
            yield DataTable(id="cat-table", cursor_type="row", classes="small-table")
            with Horizontal(classes="buttons"):
                yield Button("+ Kategoria wydatków", id="add-cat-expense")
                yield Button("+ Kategoria przychodów", id="add-cat-income")
                yield Button("Usuń zaznaczoną", id="del-cat", variant="error")

            yield Label("Konta", classes="section-title")
            yield DataTable(id="acc-table", cursor_type="row", classes="small-table")
            with Horizontal(classes="buttons"):
                yield Button("+ Konto", id="add-acc")
                yield Button("Usuń zaznaczone", id="del-acc", variant="error")

            yield Label("Transakcje cykliczne", classes="section-title")
            yield DataTable(id="rec-table", cursor_type="row", classes="small-table")
            with Horizontal(classes="buttons"):
                yield Button("Usuń zaznaczoną regułę", id="del-rec", variant="error")

            yield Label("Dane", classes="section-title")
            with Horizontal(classes="setting"):
                yield Label("Folder eksportu", classes="setting-label")
                yield Input(s.export_dir, id="s-export_dir")
            with Horizontal(classes="buttons"):
                yield Button("Eksport CSV", id="export-csv", variant="primary")
                yield Button("Kopia zapasowa JSON", id="export-json", variant="primary")
            with Horizontal(classes="setting"):
                yield Label("Import z pliku", classes="setting-label")
                yield Input(placeholder="ścieżka do .csv lub .json", id="import-path")
                yield Button("Importuj", id="import")
            with Horizontal(classes="buttons"):
                yield Button("Wczytaj dane demonstracyjne", id="reset-demo", variant="warning")
                yield Button("Usuń wszystkie dane", id="reset-empty", variant="error")
            yield Label(f"Baza danych: {self.ctrl.repo.path}", classes="hint")

    def on_mount(self) -> None:
        self.query_one("#cat-table", DataTable).add_columns("Ikona", "Nazwa", "Typ")
        self.query_one("#acc-table", DataTable).add_columns("Nazwa", "Saldo początkowe",
                                                            "Saldo bieżące")
        self.query_one("#rec-table", DataTable).add_columns("Opis", "Kwota", "Co ile",
                                                            "Następna")
        super().on_mount()

    # ----------------------------------------------------------- tabele
    def refresh_all(self) -> None:
        self._fill_categories()
        self._fill_accounts()
        self._fill_recurring()

    def on_model_event(self, event: Event) -> None:
        if isinstance(event, CategoriesChanged):
            self._fill_categories()
        elif isinstance(event, (AccountsChanged, TransactionAdded, TransactionUpdated,
                                TransactionDeleted)):
            self._fill_accounts()
        elif isinstance(event, RecurringChanged):
            self._fill_recurring()
        elif isinstance(event, DataReloaded):
            self.refresh_all()

    def _fill_categories(self) -> None:
        t = self.query_one("#cat-table", DataTable)
        t.clear()
        for c in self.ctrl.categories():
            t.add_row(c.icon, c.name, c.kind.label, key=str(c.id))

    def _fill_accounts(self) -> None:
        t = self.query_one("#acc-table", DataTable)
        t.clear()
        for a, bal in self.ctrl.account_balances():
            t.add_row(a.name, Text(self.ctrl.fmt_money(a.initial_cents), justify="right"),
                      self.money_text(bal, signed=False), key=str(a.id))

    def _fill_recurring(self) -> None:
        t = self.query_one("#rec-table", DataTable)
        t.clear()
        for r in self.ctrl.recurring_rows():
            color = self.color("success" if r.kind is Kind.INCOME else "error")
            t.add_row(r.text, Text(r.amount_text, style=color, justify="right"),
                      r.interval_text, r.next_text, key=str(r.id))
        if not t.row_count:
            t.add_row(Text("brak reguł: zaznacz 'Powtarzaj' przy dodawaniu transakcji",
                           style="dim"), "", "", "")

    @staticmethod
    def _selected_key(table: DataTable) -> int | None:
        if not table.row_count:
            return None
        key = table.coordinate_to_cell_key(table.cursor_coordinate).row_key.value
        return int(key) if key and key.isdigit() else None

    # ------------------------------------------------- zmiany ustawień
    @on(Select.Changed)
    def _select_changed(self, event: Select.Changed) -> None:
        sid = event.select.id or ""
        if sid.startswith("s-") and event.value is not Select.NULL:
            self.ctrl.update_settings(**{sid[2:]: event.value})

    @on(Switch.Changed)
    def _switch_changed(self, event: Switch.Changed) -> None:
        self.ctrl.update_settings(**{event.switch.id[2:]: event.value})

    @on(Input.Changed, "#s-month_start_day, #s-budget_warn_pct")
    def _int_changed(self, event: Input.Changed) -> None:
        key = event.input.id[2:]
        lo, hi = (1, 28) if key == "month_start_day" else (1, 100)
        err = self.query_one(f"#err-{key}", Label)
        try:
            value = int(event.value)
            if not lo <= value <= hi:
                raise ValueError
        except ValueError:
            err.update(f"✗ wpisz liczbę {lo}-{hi}")
            return
        err.update("")
        self.ctrl.update_settings(**{key: value})

    @on(Input.Changed, "#s-export_dir")
    def _dir_changed(self, event: Input.Changed) -> None:
        if event.value.strip():
            self.ctrl.update_settings(export_dir=event.value.strip())

    # ---------------------------------------------- kategorie i konta
    @on(Button.Pressed, "#add-cat-expense, #add-cat-income")
    def _add_category(self, event: Button.Pressed) -> None:
        kind = Kind.INCOME if event.button.id.endswith("income") else Kind.EXPENSE
        spec = FormSpec(f"Nowa kategoria: {kind.label.lower()}", [
            FieldSpec("name", "Nazwa", placeholder="np. Kawa"),
            FieldSpec("icon", "Ikona (emoji lub znak)", "•", placeholder="np. ☕"),
        ])

        def save(v: dict):
            return self.ctrl.add_category(v["name"], v["icon"], kind)

        self.app.push_screen(FieldsScreen(spec, save), lambda r: r and self.app.notify(
            f"Dodano kategorię {r.display}"))

    @on(Button.Pressed, "#del-cat")
    def _del_category(self) -> None:
        cat_id = self._selected_key(self.query_one("#cat-table", DataTable))
        if cat_id is not None:
            self._guarded(lambda: self.ctrl.delete_category(cat_id), "Usunięto kategorię")

    @on(Button.Pressed, "#add-acc")
    def _add_account(self) -> None:
        spec = FormSpec("Nowe konto", [
            FieldSpec("name", "Nazwa", placeholder="np. Konto oszczędnościowe"),
            FieldSpec("initial", "Saldo początkowe (zł)", "", placeholder="0"),
        ])
        self.app.push_screen(
            FieldsScreen(spec, lambda v: self.ctrl.add_account(v["name"], v["initial"])),
            lambda r: r and self.app.notify(f"Dodano konto {r.name}"))

    @on(Button.Pressed, "#del-acc")
    def _del_account(self) -> None:
        acc_id = self._selected_key(self.query_one("#acc-table", DataTable))
        if acc_id is not None:
            self._guarded(lambda: self.ctrl.delete_account(acc_id), "Usunięto konto")

    @on(Button.Pressed, "#del-rec")
    def _del_recurring(self) -> None:
        rid = self._selected_key(self.query_one("#rec-table", DataTable))
        if rid is not None:
            self.ctrl.delete_recurring(rid)
            self.app.notify("Usunięto regułę cykliczną")

    def _guarded(self, action, success: str) -> None:
        try:
            action()
        except ValidationError as exc:
            self.app.notify(str(exc), title="Nie można", severity="error")
            return
        self.app.notify(success)

    # ------------------------------------------------------------ dane
    @on(Button.Pressed, "#export-csv, #export-json")
    def _export(self, event: Button.Pressed) -> None:
        fmt = event.button.id.split("-")[1]
        try:
            path, n = self.ctrl.export_data(fmt)
        except OSError as exc:
            self.app.notify(str(exc), title="Błąd eksportu", severity="error")
            return
        self.app.notify(f"Zapisano {n} transakcji do\n{path}", title="Eksport", timeout=8)
        self.query_one("#import-path", Input).value = str(path)

    @on(Button.Pressed, "#import")
    @on(Input.Submitted, "#import-path")
    def _import(self) -> None:
        path = self.query_one("#import-path", Input).value
        is_json = Path(path).suffix.lower() == ".json"

        def run(confirmed: bool | None = True) -> None:
            if not confirmed:
                return
            try:
                n = self.ctrl.import_data(path)
            except ValidationError as exc:
                self.app.notify(str(exc), title="Import", severity="error")
                return
            self.app.notify(f"Wczytano {n} transakcji", title="Import")

        if is_json:
            self.app.push_screen(ConfirmScreen(
                "Przywrócić kopię zapasową?",
                "Import JSON zastąpi WSZYSTKIE obecne dane.", "Przywróć"), run)
        else:
            run()

    @on(Button.Pressed, "#reset-demo, #reset-empty")
    def _reset(self, event: Button.Pressed) -> None:
        demo = event.button.id == "reset-demo"
        msg = ("Obecne dane zostaną zastąpione przykładowymi." if demo
               else "Wszystkie transakcje, budżety i reguły zostaną usunięte.")

        def run(ok: bool | None) -> None:
            if ok:
                self.ctrl.reset_data(demo)
                self.app.notify("Dane zostały zresetowane")

        self.app.push_screen(ConfirmScreen("Na pewno?", msg + "\nTej operacji nie można cofnąć.",
                                           "Tak, wyczyść"), run)

    def focus_default(self) -> None:
        self.query_one("#s-theme", Select).focus()
