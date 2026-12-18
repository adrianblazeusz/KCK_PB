"""Okna dialogowe widoku graficznego."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Callable

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup, QComboBox, QCompleter, QDateEdit, QDialog, QGridLayout, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QTextBrowser, QVBoxLayout, QWidget,
)

from ...controller import AppController, ValidationError
from ...controller.validation import check_amount
from ...model.entities import Interval, Kind
from ...model.money import format_money, parse_amount
from ..common import FormSpec
from .style import palette_for
from .widgets import button, label, set_prop

QT_DATE_FORMATS = {"%d.%m.%Y": "dd.MM.yyyy", "%Y-%m-%d": "yyyy-MM-dd", "%d/%m/%Y": "dd/MM/yyyy"}


def confirm(parent: QWidget, title: str, text: str, yes: str = "Tak") -> bool:
    """Pytanie z bezpieczną opcją domyślną (Anuluj)."""
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(f"<b>{title}</b>")
    box.setInformativeText(text)
    box.setIcon(QMessageBox.Warning)
    yes_btn = box.addButton(yes, QMessageBox.DestructiveRole)
    no_btn = box.addButton("Anuluj", QMessageBox.RejectRole)
    box.setDefaultButton(no_btn)
    box.setEscapeButton(no_btn)
    box.exec()
    return box.clickedButton() is yes_btn


def _combo(items: list[tuple[str, Any]], value: Any = None) -> QComboBox:
    combo = QComboBox()
    for text, data in items:
        combo.addItem(text, data)
    if value is not None:
        idx = combo.findData(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)
    return combo


class TransactionDialog(QDialog):
    """Dodawanie i edycja transakcji. Walidacja w locie, błędy pod polami, podgląd."""

    def __init__(self, ctrl: AppController, tx_id: int | None = None,
                 kind: Kind = Kind.EXPENSE, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.ctrl = ctrl
        self.tx_id = tx_id
        self.saved_id: int | None = None
        init = ctrl.transaction_form(tx_id) if tx_id else ctrl.default_form(kind)
        self.kind = Kind(init["kind"])
        self.setWindowTitle("Edycja transakcji" if tx_id else "Nowa transakcja")
        self.setMinimumWidth(560)
        self.errors: dict[str, QLabel] = {}
        self.fields: dict[str, QWidget] = {}
        self.pal = getattr(parent, "pal", None) or palette_for(ctrl.settings.theme)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(6)
        root.addWidget(label(self.windowTitle(), "sectionTitle"))

        # typ: dwa przełączniki działające jak segmentowany przycisk
        toggle = QHBoxLayout()
        self.kind_group = QButtonGroup(self)
        self.btn_expense = button("▼  Wydatek", "toggle")
        self.btn_expense.setProperty("kind", "expense")
        self.btn_income = button("▲  Przychód", "toggle")
        self.btn_income.setProperty("kind", "income")
        for b in (self.btn_expense, self.btn_income):
            b.setCheckable(True)
            self.kind_group.addButton(b)
            toggle.addWidget(b)
        (self.btn_income if self.kind is Kind.INCOME else self.btn_expense).setChecked(True)
        self.kind_group.buttonToggled.connect(self._kind_changed)
        root.addLayout(toggle)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(2)
        root.addLayout(grid)

        self.amount = QLineEdit(init["amount"])
        self.amount.setObjectName("amountEdit")
        self.amount.setPlaceholderText("0,00")
        self.currency = _combo([(c, c) for c in ctrl.currency_codes()], init["currency"])
        self._field(grid, 0, 0, "amount", "Kwota", self.amount, colspan=2)
        self._field(grid, 0, 2, "currency", "Waluta", self.currency)

        self.date = QDateEdit()
        self.date.setCalendarPopup(True)
        self.date.setDisplayFormat(QT_DATE_FORMATS.get(ctrl.settings.date_format, "dd.MM.yyyy"))
        d = self._initial_date(init["date"])
        self.date.setDate(QDate(d.year, d.month, d.day))
        date_box = QWidget()
        date_lay = QHBoxLayout(date_box)
        date_lay.setContentsMargins(0, 0, 0, 0)
        date_lay.addWidget(self.date, 1)
        for text, delta in (("Dziś", 0), ("Wczoraj", 1)):
            b = button(text, "ghost", f"Ustaw datę: {text.lower()}")
            b.clicked.connect(lambda _=False, dd=delta: self._set_date(dd))
            date_lay.addWidget(b)
        self._field(grid, 3, 0, "date", "Data", date_box, colspan=3, focus=self.date)

        self.category = _combo(self._category_items(), init["category_id"])
        self.account = _combo([(a.name, a.id) for a in ctrl.accounts()], init["account_id"])
        self._field(grid, 6, 0, "category_id", "Kategoria", self.category, colspan=2)
        self._field(grid, 6, 2, "account_id", "Konto", self.account)

        self.note = QLineEdit(init["note"])
        self.note.setMaxLength(120)
        self.note.setPlaceholderText("np. zakupy w Biedronce")
        notes = sorted({r.note for r in ctrl.list_transactions() if r.note})
        completer = QCompleter(notes, self)
        completer.setCaseSensitivity(Qt.CaseInsensitive)
        completer.setFilterMode(Qt.MatchContains)
        self.note.setCompleter(completer)
        self._field(grid, 9, 0, "note", "Opis (opcjonalnie, podpowiada wcześniejsze)",
                    self.note, colspan=3)

        self.repeat = None
        if tx_id is None:
            self.repeat = _combo([("Nie powtarzaj", "")] + [(i.label, i.value) for i in Interval])
            self._field(grid, 12, 0, "repeat", "Powtarzaj", self.repeat, colspan=3)

        self.preview = QLabel()
        self.preview.setObjectName("preview")
        root.addSpacing(8)
        root.addWidget(self.preview)
        self.general_error = label("", "error")
        root.addWidget(self.general_error)

        buttons = QHBoxLayout()
        buttons.addWidget(label("Enter: zapisz · Esc: anuluj · Ctrl+T: wydatek/przychód", "hint"))
        buttons.addStretch(1)
        cancel = button("Anuluj")
        cancel.clicked.connect(self.reject)
        self.save_btn = button("Zapisz", "primary")
        self.save_btn.setDefault(True)
        self.save_btn.clicked.connect(self.save)
        buttons.addWidget(cancel)
        buttons.addWidget(self.save_btn)
        root.addSpacing(8)
        root.addLayout(buttons)

        QShortcut(QKeySequence("Ctrl+S"), self, self.save)
        QShortcut(QKeySequence("Ctrl+T"), self, self._toggle_kind)

        self.amount.textChanged.connect(self._amount_changed)
        for w in (self.currency, self.category, self.account):
            w.currentIndexChanged.connect(self._update_preview)
        self.note.textChanged.connect(self._update_preview)
        self.date.dateChanged.connect(self._update_preview)
        self._update_preview()
        self.amount.setFocus()
        self.amount.selectAll()

    # ------------------------------------------------------------ budowa
    def _field(self, grid: QGridLayout, row: int, col: int, key: str, title: str,
               widget: QWidget, colspan: int = 1, focus: QWidget | None = None) -> None:
        lbl = label(title, "fieldLabel")
        lbl.setBuddy(focus or widget)
        """Pole zajmuje trzy wiersze siatki: etykieta, widget, komunikat błędu."""
        grid.addWidget(lbl, row, col, 1, colspan)
        grid.addWidget(widget, row + 1, col, 1, colspan)
        err = label("", "error")
        err.hide()
        grid.addWidget(err, row + 2, col, 1, colspan)
        self.errors[key] = err
        self.fields[key] = focus or widget

    def _initial_date(self, text: str) -> date:
        from ...controller.validation import parse_date
        try:
            return parse_date(text, self.ctrl.settings.date_format, self.ctrl.today())
        except ValueError:
            return self.ctrl.today()

    def _category_items(self) -> list[tuple[str, int]]:
        return [(c.display, c.id) for c in self.ctrl.categories(self.kind)]

    # ------------------------------------------------------------ reakcje
    def _set_date(self, days_ago: int) -> None:
        d = self.ctrl.today() - timedelta(days=days_ago)
        self.date.setDate(QDate(d.year, d.month, d.day))

    def _toggle_kind(self) -> None:
        (self.btn_income if self.kind is Kind.EXPENSE else self.btn_expense).setChecked(True)

    def _kind_changed(self, btn, checked: bool) -> None:
        if not checked:
            return
        self.kind = Kind.INCOME if btn is self.btn_income else Kind.EXPENSE
        self.category.blockSignals(True)
        self.category.clear()
        for text, data in self._category_items():
            self.category.addItem(text, data)
        last = self.ctrl.default_form(self.kind)["category_id"]
        idx = self.category.findData(last)
        self.category.setCurrentIndex(max(0, idx))
        self.category.blockSignals(False)
        self._show_error("category_id", None)
        self._update_preview()

    def _amount_changed(self, text: str) -> None:
        self._show_error("amount", check_amount(text) if text else None)
        self._update_preview()

    def _show_error(self, key: str, msg: str | None) -> None:
        err = self.errors.get(key)
        if err is None:
            self.general_error.setText(f"✗ {msg}" if msg else "")
            return
        err.setText(f"✗ {msg}" if msg else "")
        err.setVisible(bool(msg))
        set_prop(self.fields[key], "invalid", bool(msg))

    def _update_preview(self) -> None:
        try:
            cents = parse_amount(self.amount.text())
            amount = format_money(self.kind.sign * cents, self.currency.currentData(), True)
        except ValueError:
            amount = "?"
        income = self.kind is Kind.INCOME
        color = self.pal.success if income else self.pal.error
        parts = [f"<span style='color:{color}; font-weight:700'>"
                 f"{'▲' if income else '▼'} {amount}</span>",
                 self.category.currentText(), self.account.currentText(),
                 self.date.date().toString(self.date.displayFormat()), self.note.text()]
        self.preview.setText("Podgląd:  " + "  ·  ".join(p for p in parts if p))

    # --------------------------------------------------------------- zapis
    def values(self) -> dict:
        qd = self.date.date()
        return {
            "kind": self.kind.value, "amount": self.amount.text(),
            "currency": self.currency.currentData(),
            "date": self.ctrl.fmt_date(date(qd.year(), qd.month(), qd.day())),
            "category_id": self.category.currentData(),
            "account_id": self.account.currentData(), "note": self.note.text(),
            "repeat": self.repeat.currentData() if self.repeat else None,
        }

    def save(self) -> None:
        for key in self.errors:
            self._show_error(key, None)
        self.general_error.setText("")
        try:
            if self.tx_id is None:
                tx = self.ctrl.add_transaction(self.values())
            else:
                tx = self.ctrl.update_transaction(self.tx_id, self.values())
        except ValidationError as exc:
            for key, msg in exc.errors.items():
                self._show_error(key, msg)
            first = next((k for k in exc.errors if k in self.fields), None)
            if first:
                self.fields[first].setFocus()
            return
        self.saved_id = tx.id
        self.accept()


class FieldsDialog(QDialog):
    """Uniwersalny formularz zbudowany z opisu ``FormSpec`` (wspólnego z TUI)."""

    def __init__(self, spec: FormSpec, on_submit: Callable[[dict], Any],
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.spec = spec
        self.on_submit = on_submit
        self.result_value: Any = None
        self.setWindowTitle(spec.title)
        self.setMinimumWidth(420)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.addWidget(label(spec.title, "sectionTitle"))
        if spec.description:
            root.addWidget(label(spec.description, "caption", wrap=True))
        self.inputs: dict[str, QWidget] = {}
        self.errors: dict[str, QLabel] = {}
        for f in spec.fields:
            lbl = label(f.label, "fieldLabel")
            root.addWidget(lbl)
            if f.options is not None:
                w = _combo(f.options, f.value)
            else:
                w = QLineEdit(str(f.value))
                w.setPlaceholderText(f.placeholder)
                w.returnPressed.connect(self.submit)
            lbl.setBuddy(w)
            root.addWidget(w)
            if f.hint:
                root.addWidget(label(f.hint, "hint"))
            err = label("", "error")
            err.hide()
            root.addWidget(err)
            self.inputs[f.key] = w
            self.errors[f.key] = err
        self.general = label("", "error")
        root.addWidget(self.general)
        row = QHBoxLayout()
        row.addStretch(1)
        cancel = button("Anuluj")
        cancel.clicked.connect(self.reject)
        ok = button(spec.submit_label, "primary")
        ok.setDefault(True)
        ok.clicked.connect(self.submit)
        row.addWidget(cancel)
        row.addWidget(ok)
        root.addLayout(row)
        if self.inputs:
            next(iter(self.inputs.values())).setFocus()

    def values(self) -> dict:
        return {k: (w.currentData() if isinstance(w, QComboBox) else w.text())
                for k, w in self.inputs.items()}

    def submit(self) -> None:
        for k, err in self.errors.items():
            err.hide()
            set_prop(self.inputs[k], "invalid", False)
        self.general.setText("")
        try:
            self.result_value = self.on_submit(self.values())
        except ValidationError as exc:
            for key, msg in exc.errors.items():
                if key in self.errors:
                    self.errors[key].setText(f"✗ {msg}")
                    self.errors[key].show()
                    set_prop(self.inputs[key], "invalid", True)
                    self.inputs[key].setFocus()
                else:
                    self.general.setText(f"✗ {msg}")
            return
        self.accept()


HELP_HTML = """
<h2>Skarbonka: skróty klawiszowe</h2>
<table cellpadding="5">
<tr><td><b>Ctrl+N</b></td><td>nowy wydatek</td></tr>
<tr><td><b>Ctrl+I</b></td><td>nowy przychód</td></tr>
<tr><td><b>Enter / dwuklik</b></td><td>edycja zaznaczonej transakcji lub budżetu</td></tr>
<tr><td><b>Delete</b></td><td>usunięcie zaznaczonej transakcji / limitu</td></tr>
<tr><td><b>Ctrl+Z</b></td><td>cofnij ostatnią zmianę</td></tr>
<tr><td><b>Ctrl+1 ... Ctrl+6</b></td><td>przejście do sekcji</td></tr>
<tr><td><b>Alt+← / Alt+→</b></td><td>poprzedni / następny miesiąc</td></tr>
<tr><td><b>Alt+Home</b></td><td>bieżący miesiąc</td></tr>
<tr><td><b>Ctrl+F</b></td><td>szukaj w transakcjach</td></tr>
<tr><td><b>F5</b></td><td>pobierz kursy walut NBP</td></tr>
<tr><td><b>F12</b></td><td>przełącz na tryb tekstowy (te same dane)</td></tr>
<tr><td><b>F1</b></td><td>ta pomoc</td></tr>
<tr><td><b>Ctrl+Q</b></td><td>wyjście</td></tr>
</table>
<h3>Formularz transakcji</h3>
<ul>
<li>Kwotę wpisz z przecinkiem lub kropką, np. <i>12,50</i>. Błędy widać od razu pod polem.</li>
<li>Przyciski <i>Dziś</i> / <i>Wczoraj</i> ustawiają datę jednym kliknięciem.</li>
<li>Opis podpowiada wcześniej użyte wpisy.</li>
<li><b>Ctrl+T</b> przełącza wydatek/przychód, <b>Enter</b> zapisuje.</li>
</ul>
<h3>Kolory i symbole</h3>
<p>▲ zielony: przychód, ▼ czerwony: wydatek. Budżet: ✓ w normie, ! blisko limitu,
✗ przekroczony (symbol zawsze towarzyszy kolorowi).</p>
"""


class HelpDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Pomoc")
        self.resize(560, 620)
        lay = QVBoxLayout(self)
        browser = QTextBrowser()
        browser.setHtml(HELP_HTML)
        lay.addWidget(browser)
        close = button("Zamknij", "primary")
        close.clicked.connect(self.accept)
        lay.addWidget(close, 0, Qt.AlignRight)
