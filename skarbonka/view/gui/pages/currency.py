"""Kursy walut NBP i kalkulator. Pobieranie w wątku roboczym (QThreadPool)."""
from __future__ import annotations

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView, QLineEdit, QProgressBar,
    QTableWidget, QTableWidgetItem,
)

from ....model.entities import Rate
from ....model.events import Event, RatesUpdated
from ....model.money import format_money
from ..widgets import Card, button, label
from .base import Page


class _Signals(QObject):
    done = Signal(object)
    failed = Signal(str)


class _Download(QRunnable):
    """Zadanie sieciowe: tylko pobiera dane, zapis robi wątek główny przez kontroler."""

    def __init__(self, ctrl) -> None:
        super().__init__()
        self.ctrl = ctrl
        self.signals = _Signals()

    def run(self) -> None:
        try:
            rates = self.ctrl.download_rates()
        except Exception as exc:  # brak sieci, timeout, zła odpowiedź
            self._emit(self.signals.failed, str(exc)[:80])
            return
        self._emit(self.signals.done, rates)

    @staticmethod
    def _emit(signal, value) -> None:
        try:
            signal.emit(value)
        except RuntimeError:
            pass  # okno zamknięto (np. przełączenie na TUI) zanim pobieranie się skończyło


class CurrencyPage(Page):
    TITLE = "Waluty"
    SUBTITLE = "Średnie kursy NBP (tabela A) i kalkulator walutowy"

    def __init__(self, window) -> None:
        super().__init__(window)
        status_row = QHBoxLayout()
        self.status = label("")
        self.status.setTextFormat(Qt.RichText)
        status_row.addWidget(self.status, 1)
        self.spinner = QProgressBar()
        self.spinner.setRange(0, 0)  # tryb nieokreślony: animowany pasek
        self.spinner.setFixedWidth(120)
        self.spinner.hide()
        status_row.addWidget(self.spinner)
        self.fetch_btn = button("⟳  Pobierz kursy (F5)", "primary")
        self.fetch_btn.clicked.connect(lambda: self.fetch(quiet=False))
        status_row.addWidget(self.fetch_btn)
        self.root.addLayout(status_row)

        conv = Card("Kalkulator walutowy")
        row = QHBoxLayout()
        self.amount = QLineEdit("100")
        self.amount.setPlaceholderText("kwota")
        self.amount.setMaximumWidth(180)
        self.src = QComboBox()
        self.dst = QComboBox()
        swap = button("⇄", tooltip="Zamień waluty")
        swap.clicked.connect(self.swap)
        for w in (self.amount, self.src, swap, self.dst):
            row.addWidget(w)
        row.addStretch(1)
        conv.layout_.addLayout(row)
        self.result = conv.add(label(""))
        self.result.setStyleSheet("font-size: 22px; font-weight: 700;")
        self.root.addWidget(conv)

        rates_card = Card("Kursy średnie")
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Kod", "Waluta", "Kurs [PLN]", "Zmiana"])
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        hh = self.table.horizontalHeader()
        hh.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        hh.setSectionResizeMode(QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.itemDoubleClicked.connect(self._use_in_converter)
        self.table.setToolTip("Dwuklik: przelicz tę walutę w kalkulatorze")
        rates_card.add(self.table, 1)
        self.root.addWidget(rates_card, 1)
        self.row_of: dict[str, int] = {}
        self.quiet = False
        self.pool = QThreadPool.globalInstance()

        self.amount.textChanged.connect(self.convert)
        self.src.currentIndexChanged.connect(self.convert)
        self.dst.currentIndexChanged.connect(self.convert)

    # ---------------------------------------------------------------- dane
    def refresh_all(self) -> None:
        self.table.setRowCount(0)
        self.row_of = {}
        for r in self.ctrl.rates():
            self._set_rate(r)
        self._fill_codes()
        self._update_status(online=None)
        self.convert()

    def _set_rate(self, r: Rate) -> None:
        """Aktualizuje istniejący wiersz waluty albo dopisuje nowy."""
        row = self.row_of.get(r.code)
        if row is None:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.row_of[r.code] = row
        chg = r.change_pct
        if chg is None:
            change = QTableWidgetItem("brak")
            change.setForeground(QColor(self.pal.muted))
        else:
            arrow = "▲" if chg > 0 else "▼" if chg < 0 else "="
            change = QTableWidgetItem(f"{arrow} {chg:+.2f}%")
            change.setForeground(QColor(self.pal.success if chg > 0 else
                                        self.pal.error if chg < 0 else self.pal.text))
        mid = QTableWidgetItem(f"{r.mid:.4f}")
        for item in (mid, change):
            item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        code = QTableWidgetItem(r.code)
        font = code.font()
        font.setBold(True)
        code.setFont(font)
        new = [code, QTableWidgetItem(r.name), mid, change]
        for col, item in enumerate(new):
            old = self.table.item(row, col)
            if old is None or old.text() != item.text():  # tylko zmienione komórki
                self.table.setItem(row, col, item)

    def _fill_codes(self) -> None:
        codes = self.ctrl.currency_codes()
        for combo, default in ((self.src, "EUR"), (self.dst, "PLN")):
            old = combo.currentData() or default
            combo.blockSignals(True)
            combo.clear()
            for c in codes:
                combo.addItem(c, c)
            combo.setCurrentIndex(max(0, combo.findData(old)))
            combo.blockSignals(False)

    def _update_status(self, online: bool | None, error: str = "") -> None:
        p = self.pal
        rates = self.ctrl.rates()
        if self.ctrl.rates_are_fallback():
            text = (f"<span style='color:{p.warning}'><b>!</b> Kursy przybliżone "
                    f"(brak połączenia z NBP).</span> Kliknij <i>Pobierz kursy</i>.")
        elif online is False:
            text = (f"<span style='color:{p.warning}'><b>! Offline:</b></span> zapisane kursy "
                    f"z dnia {rates[0].effective_date}.")
        else:
            text = (f"<span style='color:{p.success}'><b>✓</b></span> Kursy NBP z dnia "
                    f"<b>{rates[0].effective_date if rates else '?'}</b>")
        if error:
            text += f" <span style='color:{p.muted}'>({error})</span>"
        self.status.setText(text)

    def on_model_event(self, event: Event) -> None:
        if isinstance(event, RatesUpdated):
            for r in self.ctrl.rates():
                self._set_rate(r)
            self._fill_codes()
            self._update_status(online=event.online)
            self.convert()

    # ------------------------------------------------------------ pobieranie
    def fetch(self, quiet: bool = False) -> None:
        self.quiet = quiet
        self.spinner.show()
        self.fetch_btn.setEnabled(False)
        job = _Download(self.ctrl)
        job.signals.done.connect(self._done)
        job.signals.failed.connect(self._failed)
        self._job = job  # utrzymuje sygnały przy życiu
        self.pool.start(job)

    def _done(self, rates: list[Rate]) -> None:
        self.spinner.hide()
        self.fetch_btn.setEnabled(True)
        self.ctrl.apply_rates(rates)  # -> RatesUpdated -> punktowa aktualizacja tabeli
        if not self.quiet:
            self.notify(f"Pobrano {len(rates)} kursów z NBP", "Waluty", "success")

    def _failed(self, error: str) -> None:
        self.spinner.hide()
        self.fetch_btn.setEnabled(True)
        self._update_status(online=False, error=error)
        if not self.quiet:
            self.notify("Nie udało się połączyć z NBP. Używam zapisanych kursów.",
                        "Tryb offline", "warning")

    # ------------------------------------------------------------ kalkulator
    def convert(self) -> None:
        src, dst = self.src.currentData(), self.dst.currentData()
        if not src or not dst:
            return
        try:
            cents = self.ctrl.convert(self.amount.text(), src, dst)
        except ValueError as exc:
            self.result.setText(f"<span style='color:{self.pal.error}; font-size:14px'>"
                                f"✗ {exc}</span>")
            return
        self.result.setText(f"{self.amount.text().strip()} {src} = "
                            f"<span style='color:{self.pal.primary}'>{format_money(cents, dst)}</span>")

    def swap(self) -> None:
        a, b = self.src.currentIndex(), self.dst.currentIndex()
        self.src.setCurrentIndex(b)
        self.dst.setCurrentIndex(a)

    def _use_in_converter(self, item) -> None:
        code = self.table.item(item.row(), 0).text()
        self.src.setCurrentIndex(self.src.findData(code))
        self.dst.setCurrentIndex(self.dst.findData("PLN"))
        self.amount.setFocus()
        self.amount.selectAll()

    def apply_palette(self) -> None:
        if self.row_of:
            self.refresh_all()

    def focus_default(self) -> None:
        self.amount.setFocus()
