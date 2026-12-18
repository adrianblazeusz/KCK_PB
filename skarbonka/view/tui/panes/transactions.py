"""Lista transakcji z filtrami, wyszukiwaniem i sortowaniem.

Po dodaniu/edycji/usunięciu transakcji tabela NIE jest budowana od nowa:
dodawany jest jeden wiersz, aktualizowane są tylko zmienione komórki
albo usuwany jest jeden wiersz.
"""
from __future__ import annotations

from datetime import date, timedelta

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.widgets import DataTable, Input, Label, Select
from textual.widgets.data_table import CellDoesNotExist, RowDoesNotExist

from ....controller import TxRow
from ....model.entities import Kind, TxFilter
from ....model.events import (
    CategoriesChanged, AccountsChanged, Event, SettingsChanged, TransactionAdded,
    TransactionDeleted, TransactionUpdated,
)
from ....model.services import add_months
from .base import Pane

COLUMNS = [("date", "Data"), ("cat", "Kategoria"), ("note", "Opis"), ("acc", "Konto"),
           ("amount", "Kwota")]
SORTS = [("date", "data"), ("amount", "kwota"), ("cat", "kategoria"), ("note", "opis")]

PERIODS = [("Bieżący okres", "cur"), ("Poprzedni okres", "prev"),
           ("Ostatnie 3 miesiące", "3m"), ("Ten rok", "year"), ("Wszystko", "all")]


class RowText(Text):
    """Tekst komórki z dołączonym wierszem danych (używany jako klucz sortowania)."""

    def __init__(self, row: TxRow) -> None:
        super().__init__(row.date_text)
        self.row = row


class TransactionsPane(Pane):
    TITLE = "Transakcje"

    BINDINGS = [
        Binding("e,enter", "edit", "Edytuj", show=True),
        Binding("d,delete", "delete", "Usuń", show=True),
        Binding("slash", "search", "Szukaj", show=True),
        Binding("s", "cycle_sort", "Sortuj", show=True),
        Binding("x", "clear_filters", "Wyczyść filtry", show=True),
    ]

    def __init__(self, **kw) -> None:
        super().__init__(**kw)
        self.rows: dict[int, TxRow] = {}
        self.sort_index = 0
        self.sort_reverse = True
        self.filter = TxFilter()

    def compose(self) -> ComposeResult:
        with Horizontal(classes="filters"):
            yield Input(placeholder="🔍 Szukaj w opisie i kategorii  [/]", id="search",
                        compact=True)
            yield Select(PERIODS, value="cur", allow_blank=False, id="flt-period",
                         compact=True)
        with Horizontal(classes="filters"):
            yield Select([("Wszystkie typy", "all"), ("▼ Wydatki", "expense"),
                          ("▲ Przychody", "income")], value="all", allow_blank=False,
                         id="flt-kind", compact=True)
            yield Select([], prompt="Każda kategoria", id="flt-cat", compact=True)
            yield Select([], prompt="Każde konto", id="flt-acc", compact=True)
        yield DataTable(id="tx-table", cursor_type="row", zebra_stripes=True)
        yield Label("", id="tx-status")

    def on_mount(self) -> None:
        table = self.query_one(DataTable)
        for key, label in COLUMNS:
            table.add_column(label, key=key)
        self._fill_filter_options()
        super().on_mount()

    def _fill_filter_options(self) -> None:
        cat = self.query_one("#flt-cat", Select)
        old = cat.value
        cat.set_options([(c.display, c.id) for c in self.ctrl.categories()])
        if old is not Select.NULL and self.ctrl.category(old):
            cat.value = old
        acc = self.query_one("#flt-acc", Select)
        old = acc.value
        acc.set_options([(a.name, a.id) for a in self.ctrl.accounts()])
        if old is not Select.NULL and self.ctrl.account(old):
            acc.value = old

    # ----------------------------------------------------------- filters
    def _build_filter(self) -> TxFilter:
        f = TxFilter(text=self.query_one("#search", Input).value.strip())
        period_key = self.query_one("#flt-period", Select).value
        today = self.ctrl.today()
        if period_key == "cur":
            p = self.ctrl.period()
            f.date_from, f.date_to = p.start, p.end
        elif period_key == "prev":
            p = self.ctrl.period(self.ctrl.period_offset - 1)
            f.date_from, f.date_to = p.start, p.end
        elif period_key == "3m":
            f.date_from = add_months(today, -3) + timedelta(days=1)
        elif period_key == "year":
            f.date_from = date(today.year, 1, 1)
        kind = self.query_one("#flt-kind", Select).value
        f.kind = None if kind == "all" else Kind(kind)
        cat = self.query_one("#flt-cat", Select).value
        f.category_id = None if cat is Select.NULL else cat
        acc = self.query_one("#flt-acc", Select).value
        f.account_id = None if acc is Select.NULL else acc
        return f

    @on(Input.Changed, "#search")
    @on(Select.Changed)
    def _filters_changed(self) -> None:
        if self.is_mounted:
            self.refresh_all()

    # ----------------------------------------------------- pełne odświeżenie
    def refresh_all(self) -> None:
        """Ładuje listę od nowa: tylko gdy zmieniły się filtry lub cały zbiór danych."""
        self.filter = self._build_filter()
        table = self.query_one(DataTable)
        selected = self._selected_id()
        table.clear()
        self.rows = {}
        for row in self.ctrl.list_transactions(self.filter):
            self._add_row(row, sort=False)
        self._sort()
        if selected is not None:
            self._move_to(selected)
        self._update_status()

    # ----------------------------------------------- aktualizacje punktowe
    def on_model_event(self, event: Event) -> None:
        if isinstance(event, TransactionAdded):
            if self.ctrl.matches(event.tx, self.filter):
                self._add_row(self.ctrl.row(event.tx))
                self._update_status()
        elif isinstance(event, TransactionUpdated):
            self._apply_update(event.new)
        elif isinstance(event, TransactionDeleted):
            self._remove_row(event.tx.id)
        elif isinstance(event, (CategoriesChanged, AccountsChanged)):
            self._fill_filter_options()
        elif isinstance(event, SettingsChanged) and not (
                {"date_format", "month_start_day", "theme"} & set(event.keys)):
            return
        else:
            self._fill_filter_options()
            self.refresh_all()

    def _cells(self, row: TxRow) -> dict[str, object]:
        note = row.note if len(row.note) <= 28 else row.note[:27] + "…"
        if row.recurring:
            note = "↻ " + note
        return {"date": RowText(row), "cat": row.category_text, "note": note,
                "acc": row.account_text, "amount": self.amount_text(row)}

    def _add_row(self, row: TxRow, sort: bool = True) -> None:
        table = self.query_one(DataTable)
        self.rows[row.id] = row
        cells = self._cells(row)
        table.add_row(*(cells[k] for k, _ in COLUMNS), key=str(row.id))
        if sort:
            self._sort()
            self._move_to(row.id)

    def _apply_update(self, tx) -> None:
        table = self.query_one(DataTable)
        matches = self.ctrl.matches(tx, self.filter)
        if tx.id not in self.rows:
            if matches:
                self._add_row(self.ctrl.row(tx))
                self._update_status()
            return
        if not matches:
            self._remove_row(tx.id)
            return
        old_cells = self._cells(self.rows[tx.id])
        new_row = self.ctrl.row(tx)
        new_cells = self._cells(new_row)
        self.rows[tx.id] = new_row
        for key, _ in COLUMNS:  # tylko komórki, które faktycznie się zmieniły
            if str(old_cells[key]) != str(new_cells[key]):
                try:
                    table.update_cell(str(tx.id), key, new_cells[key], update_width=True)
                except CellDoesNotExist:
                    pass
        self._sort()
        self._update_status()

    def _remove_row(self, tx_id: int) -> None:
        if tx_id not in self.rows:
            return
        del self.rows[tx_id]
        try:
            self.query_one(DataTable).remove_row(str(tx_id))
        except RowDoesNotExist:
            pass
        self._update_status()

    # ------------------------------------------------------------ helpers
    def _sort(self) -> None:
        key, _ = SORTS[self.sort_index]
        getters = {
            "date": lambda r: (r.date, r.id),
            "amount": lambda r: abs(r.signed_base_cents),
            "cat": lambda r: r.category_text.lower(),
            "note": lambda r: r.note.lower(),
        }
        getter = getters[key]
        # Komórka "date" to RowText, który zna swój wiersz (TxRow), więc
        # sortujemy po prawdziwych wartościach, a nie po sformatowanym tekście.
        rows = self.rows
        self.query_one(DataTable).sort("date", key=lambda cell: getter(rows[cell.row.id]),
                                       reverse=self.sort_reverse)

    def _selected_id(self) -> int | None:
        table = self.query_one(DataTable)
        if not table.row_count:
            return None
        try:
            key = table.coordinate_to_cell_key(table.cursor_coordinate).row_key
        except CellDoesNotExist:
            return None
        return int(key.value)

    def _move_to(self, tx_id: int) -> None:
        table = self.query_one(DataTable)
        try:
            table.move_cursor(row=table.get_row_index(str(tx_id)))
        except RowDoesNotExist:
            pass

    def _update_status(self) -> None:
        total = sum(r.signed_base_cents for r in self.rows.values())
        n = len(self.rows)
        word = "transakcja" if n == 1 else ("transakcje" if 2 <= n % 10 <= 4 and
                                            not 12 <= n % 100 <= 14 else "transakcji")
        sort_name = SORTS[self.sort_index][1]
        arrow = "↓" if self.sort_reverse else "↑"
        status = Text()
        status.append(f" {n} {word}  ·  suma: ")
        status.append_text(self.money_text(total))
        status.append(f"  ·  sortowanie: {sort_name} {arrow}", "dim")
        self.query_one("#tx-status", Label).update(status)

    # ------------------------------------------------------------ actions
    def action_edit(self) -> None:
        tx_id = self._selected_id()
        if tx_id is not None:
            self.skarbonka.open_transaction_form(tx_id)

    def action_delete(self) -> None:
        tx_id = self._selected_id()
        if tx_id is not None:
            self.skarbonka.delete_transaction(tx_id)

    def action_search(self) -> None:
        self.query_one("#search", Input).focus()

    def action_cycle_sort(self) -> None:
        if self.sort_reverse is False:
            self.sort_index = (self.sort_index + 1) % len(SORTS)
        self.sort_reverse = not self.sort_reverse
        self._sort()
        self._update_status()

    def action_clear_filters(self) -> None:
        self.query_one("#search", Input).value = ""
        self.query_one("#flt-period", Select).value = "cur"
        self.query_one("#flt-kind", Select).value = "all"
        self.query_one("#flt-cat", Select).clear()
        self.query_one("#flt-acc", Select).clear()
        self.refresh_all()

    @on(DataTable.HeaderSelected)
    def _header(self, event: DataTable.HeaderSelected) -> None:
        keys = [k for k, _ in SORTS]
        col = event.column_key.value
        if col in keys:
            idx = keys.index(col)
            self.sort_reverse = not self.sort_reverse if idx == self.sort_index else True
            self.sort_index = idx
            self._sort()
            self._update_status()

    @on(DataTable.RowSelected)
    def _row_selected(self) -> None:
        self.action_edit()

    def focus_default(self) -> None:
        self.query_one(DataTable).focus()
