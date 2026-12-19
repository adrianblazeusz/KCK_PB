"""Lista transakcji: model Qt (QAbstractTableModel) z punktowymi aktualizacjami.

* dodanie transakcji  -> ``beginInsertRows`` (jeden wiersz),
* edycja              -> ``dataChanged`` tylko dla zmienionych kolumn,
* usunięcie           -> ``beginRemoveRows`` (jeden wiersz),
* zmiana filtrów      -> pełne przeładowanie (zmienia się cały zbiór danych).
"""
from __future__ import annotations

from datetime import date, timedelta

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QSortFilterProxyModel, Qt
from PySide6.QtGui import QAction, QColor, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView, QLineEdit, QMenu, QTableView,
)

from ....controller import TxRow
from ....model.entities import Kind, TxFilter
from ....model.events import (
    AccountsChanged, CategoriesChanged, Event, SettingsChanged, TransactionAdded,
    TransactionDeleted, TransactionUpdated,
)
from ....model.money import format_money
from ....model.services import add_months
from ...common import PERIOD_FILTERS, plural_transactions
from ..widgets import label
from .base import Page

COLUMNS = ["Data", "Kategoria", "Opis", "Konto", "Kwota"]
ID_ROLE = Qt.UserRole + 1
SORT_ROLE = Qt.UserRole + 2


class TxTableModel(QAbstractTableModel):
    def __init__(self, page: "TransactionsPage") -> None:
        super().__init__()
        self.page = page
        self.rows: list[TxRow] = []
        self.index_of: dict[int, int] = {}

    # --------------------------------------------------------- interfejs Qt
    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(COLUMNS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return COLUMNS[section]
        return None

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        r = self.rows[index.row()]
        col = index.column()
        if role == Qt.DisplayRole:
            return self._cell(r, col)
        if role == Qt.ForegroundRole and col == 4:
            return QColor(self.page.pal.success if r.kind is Kind.INCOME else self.page.pal.error)
        if role == Qt.TextAlignmentRole and col == 4:
            return int(Qt.AlignRight | Qt.AlignVCenter)
        if role == Qt.ToolTipRole and r.recurring:
            return "Transakcja cykliczna"
        if role == ID_ROLE:
            return r.id
        if role == SORT_ROLE:
            return [r.date.toordinal() * 10_000_000 + r.id, r.category_text.lower(), r.note.lower(),
                    r.account_text.lower(), r.signed_base_cents][col]
        return None

    @staticmethod
    def _cell(r: TxRow, col: int) -> str:
        if col == 0:
            return r.date_text
        if col == 1:
            return r.category_text
        if col == 2:
            return ("↻ " if r.recurring else "") + r.note
        if col == 3:
            return r.account_text
        arrow = "▲" if r.kind is Kind.INCOME else "▼"
        return f"{arrow} {r.amount_text}"

    # ------------------------------------------------------ zmiany danych
    def reset(self, rows: list[TxRow]) -> None:
        self.beginResetModel()
        self.rows = list(rows)
        self._reindex()
        self.endResetModel()

    def _reindex(self) -> None:
        self.index_of = {r.id: i for i, r in enumerate(self.rows)}

    def add(self, row: TxRow) -> None:
        n = len(self.rows)
        self.beginInsertRows(QModelIndex(), n, n)
        self.rows.append(row)
        self.index_of[row.id] = n
        self.endInsertRows()

    def update(self, row: TxRow) -> list[int]:
        """Podmienia wiersz i zgłasza zmianę tylko kolumn o innej treści."""
        i = self.index_of[row.id]
        old = self.rows[i]
        self.rows[i] = row
        changed = [c for c in range(len(COLUMNS)) if self._cell(old, c) != self._cell(row, c)]
        for c in changed:
            idx = self.index(i, c)
            self.dataChanged.emit(idx, idx)
        return changed

    def remove(self, tx_id: int) -> None:
        i = self.index_of.get(tx_id)
        if i is None:
            return
        self.beginRemoveRows(QModelIndex(), i, i)
        del self.rows[i]
        self._reindex()
        self.endRemoveRows()


class TransactionsPage(Page):
    TITLE = "Transakcje"
    SUBTITLE = "Wyszukuj, filtruj i edytuj (dwuklik lub Enter)"

    def __init__(self, window) -> None:
        super().__init__(window)
        bar = QHBoxLayout()
        bar.setSpacing(10)
        self.search = QLineEdit()
        self.search.setPlaceholderText("🔍  Szukaj w opisie i kategorii  (Ctrl+F)")
        self.search.setClearButtonEnabled(True)
        bar.addWidget(self.search, 2)
        self.period = QComboBox()
        for text, key in PERIOD_FILTERS:
            self.period.addItem(text, key)
        self.kind = QComboBox()
        for text, key in (("Wszystkie typy", None), ("▼ Wydatki", "expense"),
                          ("▲ Przychody", "income")):
            self.kind.addItem(text, key)
        self.category = QComboBox()
        self.account = QComboBox()
        for w in (self.period, self.kind, self.category, self.account):
            bar.addWidget(w, 1)
        self.root.addLayout(bar)

        self.model = TxTableModel(self)
        self.proxy = QSortFilterProxyModel(self)
        self.proxy.setSourceModel(self.model)
        self.proxy.setSortRole(SORT_ROLE)
        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(0, Qt.DescendingOrder)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(34)
        hh = self.table.horizontalHeader()
        hh.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        hh.setSectionResizeMode(QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        hh.setHighlightSections(False)
        self.table.doubleClicked.connect(lambda _: self.edit_selected())
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._context_menu)
        self.root.addWidget(self.table, 1)

        self.status = label("", "caption")
        self.root.addWidget(self.status)

        for action_text, key, slot in (("Edytuj", Qt.Key_Return, self.edit_selected),
                                       ("Usuń", QKeySequence.Delete, self.delete_selected)):
            act = QAction(action_text, self.table)
            act.setShortcut(QKeySequence(key))
            act.setShortcutContext(Qt.WidgetShortcut)
            act.triggered.connect(slot)
            self.table.addAction(act)

        self._fill_filter_options()
        self.search.textChanged.connect(self.refresh_all)
        for w in (self.period, self.kind, self.category, self.account):
            w.currentIndexChanged.connect(self.refresh_all)
        self.filter = TxFilter()

    # ------------------------------------------------------------- filtry
    def _fill_filter_options(self) -> None:
        for combo, items, first in (
                (self.category, [(c.display, c.id) for c in self.ctrl.categories()],
                 "Każda kategoria"),
                (self.account, [(a.name, a.id) for a in self.ctrl.accounts()], "Każde konto")):
            old = combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            combo.addItem(first, None)
            for text, data in items:
                combo.addItem(text, data)
            idx = combo.findData(old)
            combo.setCurrentIndex(max(0, idx))
            combo.blockSignals(False)

    def _build_filter(self) -> TxFilter:
        f = TxFilter(text=self.search.text().strip())
        key = self.period.currentData()
        today = self.ctrl.today()
        if key == "cur":
            p = self.ctrl.period()
            f.date_from, f.date_to = p.start, p.end
        elif key == "prev":
            p = self.ctrl.period(self.ctrl.period_offset - 1)
            f.date_from, f.date_to = p.start, p.end
        elif key == "3m":
            f.date_from = add_months(today, -3) + timedelta(days=1)
        elif key == "year":
            f.date_from = date(today.year, 1, 1)
        kind = self.kind.currentData()
        f.kind = Kind(kind) if kind else None
        f.category_id = self.category.currentData()
        f.account_id = self.account.currentData()
        return f

    def clear_filters(self) -> None:
        for w in (self.period, self.kind, self.category, self.account):
            w.blockSignals(True)
            w.setCurrentIndex(0)
            w.blockSignals(False)
        self.search.clear()
        self.refresh_all()

    # ---------------------------------------------------------- odświeżanie
    def refresh_all(self) -> None:
        self.filter = self._build_filter()
        selected = self.selected_id()
        self.model.reset(self.ctrl.list_transactions(self.filter))
        if selected is not None:
            self.select_id(selected)
        self._update_status()

    def on_model_event(self, event: Event) -> None:
        if isinstance(event, TransactionAdded):
            if self.ctrl.matches(event.tx, self.filter):
                self.model.add(self.ctrl.row(event.tx))
                self.select_id(event.tx.id)
                self._update_status()
        elif isinstance(event, TransactionUpdated):
            tx = event.new
            inside = tx.id in self.model.index_of
            matches = self.ctrl.matches(tx, self.filter)
            if inside and matches:
                self.model.update(self.ctrl.row(tx))
            elif inside:
                self.model.remove(tx.id)
            elif matches:
                self.model.add(self.ctrl.row(tx))
            self._update_status()
        elif isinstance(event, TransactionDeleted):
            self.model.remove(event.tx.id)
            self._update_status()
        elif isinstance(event, (CategoriesChanged, AccountsChanged)):
            self._fill_filter_options()
        elif isinstance(event, SettingsChanged) and not (
                {"date_format", "month_start_day"} & set(event.keys)):
            return
        else:
            self._fill_filter_options()
            self.refresh_all()

    def apply_palette(self) -> None:
        if self.model.rows:  # kolor kwot zależy od motywu
            self.model.dataChanged.emit(self.model.index(0, 4),
                                        self.model.index(len(self.model.rows) - 1, 4))

    def _update_status(self) -> None:
        rows = self.model.rows
        total = sum(r.signed_base_cents for r in rows)
        color = self.money_color(total)
        self.status.setText(f"{len(rows)} {plural_transactions(len(rows))}  ·  suma: "
                            f"<b style='color:{color}'>{format_money(total, signed=True)}</b>"
                            f"  ·  kliknij nagłówek kolumny, aby sortować")

    # ------------------------------------------------------------ zaznaczenie
    def selected_id(self) -> int | None:
        idx = self.table.currentIndex()
        if not idx.isValid():
            return None
        return idx.data(ID_ROLE)

    def select_id(self, tx_id: int) -> None:
        row = self.model.index_of.get(tx_id)
        if row is None:
            return
        idx = self.proxy.mapFromSource(self.model.index(row, 0))
        self.table.setCurrentIndex(idx)
        self.table.scrollTo(idx)

    def edit_selected(self) -> None:
        tx_id = self.selected_id()
        if tx_id is not None:
            self.window_.open_transaction(tx_id)

    def delete_selected(self) -> None:
        tx_id = self.selected_id()
        if tx_id is not None:
            self.window_.delete_transaction(tx_id)

    def _context_menu(self, pos) -> None:
        if self.selected_id() is None:
            return
        menu = QMenu(self)
        menu.addAction("✎  Edytuj", self.edit_selected)
        menu.addAction("🗑  Usuń", self.delete_selected)
        menu.addSeparator()
        menu.addAction("Wyczyść filtry", self.clear_filters)
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def focus_default(self) -> None:
        self.table.setFocus()
        if not self.table.currentIndex().isValid() and self.proxy.rowCount():
            self.table.selectRow(0)

    def focus_search(self) -> None:
        self.search.setFocus()
        self.search.selectAll()
