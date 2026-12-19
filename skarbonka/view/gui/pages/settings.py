"""Ustawienia: wygląd, preferencje, kategorie, konta, transakcje cykliczne, dane."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QFileDialog, QFormLayout, QGridLayout,
    QHBoxLayout, QHeaderView, QLineEdit, QScrollArea, QSpinBox, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from ....controller import ValidationError
from ....controller.validation import DATE_FORMATS
from ....model.entities import Kind
from ....model.events import (
    AccountsChanged, CategoriesChanged, DataReloaded, Event, RecurringChanged,
    TransactionAdded, TransactionDeleted, TransactionUpdated,
)
from ....model.money import format_money
from ...common import THEME_NAMES, FieldSpec, FormSpec
from ..dialogs import FieldsDialog, confirm
from ..widgets import Card, button, label
from .base import Page


def _table(headers: list[str], stretch: int = 0) -> QTableWidget:
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.verticalHeader().hide()
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.setShowGrid(False)
    t.setAlternatingRowColors(True)
    t.setMinimumHeight(190)
    hh = t.horizontalHeader()
    hh.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    hh.setSectionResizeMode(QHeaderView.ResizeToContents)
    hh.setSectionResizeMode(stretch, QHeaderView.Stretch)
    return t


class SettingsPage(Page):
    TITLE = "Ustawienia"
    SUBTITLE = "Zmiany zapisują się od razu i obowiązują w obu trybach"

    def __init__(self, window) -> None:
        super().__init__(window)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        body = QWidget()
        lay = QVBoxLayout(body)
        lay.setContentsMargins(0, 0, 8, 0)
        lay.setSpacing(14)
        scroll.setWidget(body)
        self.root.addWidget(scroll)
        s = self.ctrl.settings

        # ---------------------------------------------------- wygląd i preferencje
        top = QGridLayout()
        top.setSpacing(14)
        look = Card("Wygląd")
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignLeft)
        form.setVerticalSpacing(10)
        self.theme = QComboBox()
        themes = dict(THEME_NAMES)
        themes.setdefault(s.theme, s.theme)
        for key, name in themes.items():
            self.theme.addItem(name, key)
        self.theme.setCurrentIndex(self.theme.findData(s.theme))
        self.theme.currentIndexChanged.connect(
            lambda: self.ctrl.update_settings(theme=self.theme.currentData()))
        form.addRow("Motyw kolorów", self.theme)
        self.animations = self._check(s.animations, "animations", "Animacje")
        form.addRow("", self.animations)
        self.splash = self._check(s.show_splash, "show_splash", "Ekran powitalny")
        form.addRow("", self.splash)
        look.layout_.addLayout(form)
        look.layout_.addStretch(1)
        top.addWidget(look, 0, 0)

        prefs = Card("Preferencje")
        form = QFormLayout()
        form.setVerticalSpacing(10)
        self.currency = QComboBox()
        for c in self.ctrl.currency_codes():
            self.currency.addItem(c, c)
        self.currency.setCurrentIndex(max(0, self.currency.findData(s.default_currency)))
        self.currency.currentIndexChanged.connect(
            lambda: self.ctrl.update_settings(default_currency=self.currency.currentData()))
        form.addRow("Domyślna waluta", self.currency)
        self.date_fmt = QComboBox()
        for fmt, name in DATE_FORMATS.items():
            self.date_fmt.addItem(name, fmt)
        self.date_fmt.setCurrentIndex(max(0, self.date_fmt.findData(s.date_format)))
        self.date_fmt.currentIndexChanged.connect(
            lambda: self.ctrl.update_settings(date_format=self.date_fmt.currentData()))
        form.addRow("Format daty", self.date_fmt)
        self.start_day = QSpinBox()
        self.start_day.setRange(1, 28)
        self.start_day.setValue(s.month_start_day)
        self.start_day.setToolTip("Np. dzień wypłaty: miesiąc liczony od tego dnia")
        self.start_day.valueChanged.connect(
            lambda v: self.ctrl.update_settings(month_start_day=v))
        form.addRow("Miesiąc zaczyna się dnia", self.start_day)
        self.warn = QSpinBox()
        self.warn.setRange(1, 100)
        self.warn.setSuffix(" %")
        self.warn.setValue(s.budget_warn_pct)
        self.warn.valueChanged.connect(lambda v: self.ctrl.update_settings(budget_warn_pct=v))
        form.addRow("Ostrzegaj przy budżecie", self.warn)
        self.confirm_delete = self._check(s.confirm_delete, "confirm_delete",
                                          "Pytaj przed usunięciem")
        form.addRow("", self.confirm_delete)
        prefs.layout_.addLayout(form)
        prefs.layout_.addStretch(1)
        top.addWidget(prefs, 0, 1)
        lay.addLayout(top)

        # ---------------------------------------------------- kategorie i konta
        mid = QGridLayout()
        mid.setSpacing(14)
        cats = Card("Kategorie")
        self.cat_table = _table(["Ikona", "Nazwa", "Typ"], stretch=1)
        cats.add(self.cat_table)
        row = QHBoxLayout()
        for text, kind in (("+ Wydatków", Kind.EXPENSE), ("+ Przychodów", Kind.INCOME)):
            b = button(text)
            b.clicked.connect(lambda _=False, k=kind: self.add_category(k))
            row.addWidget(b)
        b = button("Usuń", "danger")
        b.clicked.connect(self.delete_category)
        row.addStretch(1)
        row.addWidget(b)
        cats.layout_.addLayout(row)
        mid.addWidget(cats, 0, 0)

        accs = Card("Konta")
        self.acc_table = _table(["Nazwa", "Saldo początkowe", "Saldo bieżące"])
        accs.add(self.acc_table)
        row = QHBoxLayout()
        b = button("+ Konto")
        b.clicked.connect(self.add_account)
        row.addWidget(b)
        row.addStretch(1)
        b = button("Usuń", "danger")
        b.clicked.connect(self.delete_account)
        row.addWidget(b)
        accs.layout_.addLayout(row)
        mid.addWidget(accs, 0, 1)
        lay.addLayout(mid)

        rec = Card("Transakcje cykliczne")
        self.rec_table = _table(["Opis", "Kwota", "Co ile", "Następna"])
        self.rec_table.setMinimumHeight(140)
        rec.add(self.rec_table)
        row = QHBoxLayout()
        row.addWidget(label("Nowe reguły dodasz w formularzu transakcji (pole Powtarzaj).", "hint"))
        row.addStretch(1)
        b = button("Usuń regułę", "danger")
        b.clicked.connect(self.delete_recurring)
        row.addWidget(b)
        rec.layout_.addLayout(row)
        lay.addWidget(rec)

        # ------------------------------------------------------------------ dane
        data = Card("Dane")
        row = QHBoxLayout()
        row.addWidget(label("Folder eksportu"))
        self.export_dir = QLineEdit(s.export_dir)
        self.export_dir.editingFinished.connect(
            lambda: self.ctrl.update_settings(export_dir=self.export_dir.text().strip() or
                                              "~/Skarbonka"))
        row.addWidget(self.export_dir, 1)
        b = button("Wybierz…")
        b.clicked.connect(self._choose_dir)
        row.addWidget(b)
        data.layout_.addLayout(row)
        row = QHBoxLayout()
        for text, fmt in (("Eksport CSV", "csv"), ("Kopia zapasowa JSON", "json")):
            b = button(text, "primary")
            b.clicked.connect(lambda _=False, f=fmt: self.window_.export(f))
            row.addWidget(b)
        b = button("Importuj z pliku…")
        b.clicked.connect(self.window_.import_file)
        row.addWidget(b)
        row.addStretch(1)
        b = button("Wczytaj dane demo", "danger")
        b.clicked.connect(lambda: self._reset(True))
        row.addWidget(b)
        b = button("Usuń wszystkie dane", "danger")
        b.clicked.connect(lambda: self._reset(False))
        row.addWidget(b)
        data.layout_.addLayout(row)
        data.add(label(f"Baza danych: {self.ctrl.repo.path}", "hint"))
        lay.addWidget(data)
        lay.addStretch(1)

    def _check(self, value: bool, key: str, text: str) -> QCheckBox:
        box = QCheckBox(text)
        box.setChecked(value)
        box.toggled.connect(lambda v: self.ctrl.update_settings(**{key: v}))
        return box

    # ------------------------------------------------------------------ tabele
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

    @staticmethod
    def _set_rows(table: QTableWidget, rows: list[tuple[int, list[QTableWidgetItem]]]) -> None:
        table.setRowCount(len(rows))
        for i, (key, items) in enumerate(rows):
            for col, item in enumerate(items):
                item.setData(Qt.UserRole, key)
                table.setItem(i, col, item)

    def _fill_categories(self) -> None:
        self._set_rows(self.cat_table, [
            (c.id, [QTableWidgetItem(c.icon), QTableWidgetItem(c.name),
                    QTableWidgetItem(c.kind.label)]) for c in self.ctrl.categories()])

    def _fill_accounts(self) -> None:
        rows = []
        for a, bal in self.ctrl.account_balances():
            cur = QTableWidgetItem(format_money(bal))
            cur.setForeground(QColor(self.money_color(bal)))
            rows.append((a.id, [QTableWidgetItem(a.name),
                                QTableWidgetItem(format_money(a.initial_cents)), cur]))
        self._set_rows(self.acc_table, rows)

    def _fill_recurring(self) -> None:
        rows = []
        for r in self.ctrl.recurring_rows():
            amount = QTableWidgetItem(r.amount_text)
            amount.setForeground(QColor(self.pal.success if r.kind is Kind.INCOME
                                        else self.pal.error))
            rows.append((r.id, [QTableWidgetItem(r.text), amount,
                                QTableWidgetItem(r.interval_text), QTableWidgetItem(r.next_text)]))
        self._set_rows(self.rec_table, rows)

    @staticmethod
    def _selected(table: QTableWidget) -> int | None:
        item = table.currentItem()
        return item.data(Qt.UserRole) if item else None

    # ------------------------------------------------------------------ akcje
    def _guarded(self, action, success: str) -> None:
        try:
            action()
        except ValidationError as exc:
            self.notify(str(exc), "Nie można", "error")
            return
        self.notify(success, severity="success")

    def add_category(self, kind: Kind) -> None:
        spec = FormSpec(f"Nowa kategoria: {kind.label.lower()}", [
            FieldSpec("name", "Nazwa", placeholder="np. Kawa"),
            FieldSpec("icon", "Ikona (emoji lub znak)", "•", placeholder="np. ☕")])
        dlg = FieldsDialog(spec, lambda v: self.ctrl.add_category(v["name"], v["icon"], kind), self)
        if dlg.exec():
            self.notify(f"Dodano kategorię {dlg.result_value.display}", severity="success")

    def delete_category(self) -> None:
        cat_id = self._selected(self.cat_table)
        if cat_id is not None:
            self._guarded(lambda: self.ctrl.delete_category(cat_id), "Usunięto kategorię")

    def add_account(self) -> None:
        spec = FormSpec("Nowe konto", [
            FieldSpec("name", "Nazwa", placeholder="np. Konto oszczędnościowe"),
            FieldSpec("initial", "Saldo początkowe (zł)", "", placeholder="0")])
        dlg = FieldsDialog(spec, lambda v: self.ctrl.add_account(v["name"], v["initial"]), self)
        if dlg.exec():
            self.notify(f"Dodano konto {dlg.result_value.name}", severity="success")

    def delete_account(self) -> None:
        acc_id = self._selected(self.acc_table)
        if acc_id is not None:
            self._guarded(lambda: self.ctrl.delete_account(acc_id), "Usunięto konto")

    def delete_recurring(self) -> None:
        rid = self._selected(self.rec_table)
        if rid is not None:
            self.ctrl.delete_recurring(rid)
            self.notify("Usunięto regułę cykliczną")

    def _choose_dir(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self, "Folder eksportu", str(Path(self.export_dir.text()).expanduser()))
        if path:
            self.export_dir.setText(path)
            self.ctrl.update_settings(export_dir=path)

    def _reset(self, demo: bool) -> None:
        text = ("Obecne dane zostaną zastąpione przykładowymi." if demo
                else "Wszystkie transakcje, budżety i reguły zostaną usunięte.")
        if confirm(self, "Na pewno?", text + "\nTej operacji nie można cofnąć.", "Tak, wyczyść"):
            self.ctrl.reset_data(demo)
            self.notify("Dane zostały zresetowane", severity="success")

    def sync_from_settings(self) -> None:
        """Ustawienia mogły zmienić się w drugim trybie lub z menu: aktualizuj kontrolki."""
        s = self.ctrl.settings
        pairs = ((self.theme, s.theme), (self.currency, s.default_currency),
                 (self.date_fmt, s.date_format))
        for combo, value in pairs:
            idx = combo.findData(value)
            if idx >= 0 and idx != combo.currentIndex():
                combo.blockSignals(True)
                combo.setCurrentIndex(idx)
                combo.blockSignals(False)

    def focus_default(self) -> None:
        self.theme.setFocus()
