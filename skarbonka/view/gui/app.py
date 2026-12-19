"""Widok graficzny (GUI) zbudowany na PySide6 / Qt.

Używa dokładnie tego samego ``AppController`` co widok tekstowy. Klawisz F12
zamyka okno i zwraca ``"tui"``: pętla w ``__main__`` uruchamia wtedy tryb tekstowy
z tym samym kontrolerem, więc żadne dane ani stan nie są tracone.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt, QThreadPool, QTimer
from PySide6.QtGui import QAction, QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QMainWindow, QStackedWidget, QVBoxLayout, QWidget,
)

from ...controller import AppController, ValidationError
from ...model.entities import Kind
from ...model.events import Event, PeriodChanged, SettingsChanged
from ..common import SECTION_KEYS, SECTIONS, UI_SECTION
from . import style
from .dialogs import HelpDialog, TransactionDialog, confirm
from .pages import (
    BudgetsPage, CurrencyPage, DashboardPage, SettingsPage, StatsPage, TransactionsPage,
)
from .pages.base import Page
from .splash import SplashWidget
from .widgets import Toast, button, label

PAGE_CLASSES = {"dashboard": DashboardPage, "transactions": TransactionsPage,
                "budgets": BudgetsPage, "stats": StatsPage, "currency": CurrencyPage,
                "settings": SettingsPage}


class MainWindow(QMainWindow):
    def __init__(self, ctrl: AppController, can_switch: bool = True) -> None:
        super().__init__()
        self.ctrl = ctrl
        self.can_switch = can_switch
        self.next_mode: str | None = None
        self.pal = style.palette_for(ctrl.settings.theme)
        self.setWindowTitle("Skarbonka")
        self.resize(1320, 840)
        self.setMinimumSize(1040, 680)
        self._apply_stylesheet()

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_sidebar())

        content = QWidget()
        content.setObjectName("page")
        c_lay = QVBoxLayout(content)
        c_lay.setContentsMargins(28, 20, 28, 20)
        c_lay.setSpacing(14)
        c_lay.addLayout(self._build_header())
        self.stack = QStackedWidget()
        self.pages: dict[str, Page] = {}
        for key in SECTION_KEYS:
            page = PAGE_CLASSES[key](self)
            self.pages[key] = page
            self.stack.addWidget(page)
        c_lay.addWidget(self.stack, 1)
        root.addWidget(content, 1)

        self.toast = Toast(central)
        self._build_menu()
        self._build_shortcuts()
        self._unsubscribe = ctrl.bus.subscribe(self._on_model_event)

        for page in self.pages.values():
            page.refresh_all()
        section = ctrl.ui_state.get(UI_SECTION, "dashboard")
        self.show_section(section if section in self.pages else "dashboard")
        self._update_period()
        self._update_undo()
        QTimer.singleShot(400, lambda: self.pages["currency"].fetch(quiet=True))

    # ================================================================ budowa
    def _apply_stylesheet(self) -> None:
        app = QApplication.instance()
        app.setStyleSheet(style.stylesheet(self.pal))

    def _build_sidebar(self) -> QFrame:
        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(240)
        lay = QVBoxLayout(side)
        lay.setContentsMargins(16, 18, 16, 18)
        logo = QLabel("🐷 Skarbonka")
        logo.setObjectName("logo")
        lay.addWidget(logo)
        self.nav = QListWidget()
        self.nav.setObjectName("nav")
        for n, (key, name, symbol) in enumerate(SECTIONS, start=1):
            item = QListWidgetItem(f"{symbol}   {name}")
            item.setData(Qt.UserRole, key)
            item.setToolTip(f"{name}  (Ctrl+{n})")
            self.nav.addItem(item)
        self.nav.setFixedHeight(len(SECTIONS) * 46)
        self.nav.currentRowChanged.connect(lambda row: self.show_section(SECTION_KEYS[row]))
        lay.addWidget(self.nav)
        lay.addSpacing(16)

        lay.addWidget(label("OKRES", "cardTitle"))
        period = QHBoxLayout()
        prev_btn = button("◀", "ghost", "Poprzedni miesiąc (Alt+←)")
        prev_btn.clicked.connect(lambda: self.ctrl.shift_period(-1))
        next_btn = button("▶", "ghost", "Następny miesiąc (Alt+→)")
        next_btn.clicked.connect(lambda: self.ctrl.shift_period(1))
        self.period_lbl = QLabel()
        self.period_lbl.setObjectName("periodLabel")
        self.period_lbl.setAlignment(Qt.AlignCenter)
        period.addWidget(prev_btn)
        period.addWidget(self.period_lbl, 1)
        period.addWidget(next_btn)
        lay.addLayout(period)
        self.today_btn = button("Wróć do bieżącego", "ghost", "Alt+Home")
        self.today_btn.clicked.connect(self.ctrl.reset_period)
        lay.addWidget(self.today_btn)
        lay.addStretch(1)

        self.switch_btn = button("⌨  Tryb tekstowy   F12", None,
                                 "Przełącz na tryb tekstowy w terminalu (te same dane)")
        self.switch_btn.clicked.connect(self.switch_mode)
        if not self.can_switch:
            self.switch_btn.setEnabled(False)
            self.switch_btn.setToolTip("Tryb tekstowy wymaga uruchomienia z terminala")
        lay.addWidget(self.switch_btn)
        lay.addWidget(label("F1 pomoc · Ctrl+N nowy wydatek", "hint"))
        return side

    def _build_header(self) -> QHBoxLayout:
        head = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(0)
        self.title_lbl = QLabel()
        self.title_lbl.setObjectName("pageTitle")
        self.subtitle_lbl = QLabel()
        self.subtitle_lbl.setObjectName("pageSubtitle")
        titles.addWidget(self.title_lbl)
        titles.addWidget(self.subtitle_lbl)
        head.addLayout(titles, 1)
        self.undo_btn = button("↶  Cofnij", "ghost", "Cofnij ostatnią zmianę (Ctrl+Z)")
        self.undo_btn.clicked.connect(self.undo)
        head.addWidget(self.undo_btn)
        inc = button("+  Przychód", "success", "Nowy przychód (Ctrl+I)")
        inc.clicked.connect(lambda: self.open_transaction(None, Kind.INCOME))
        head.addWidget(inc)
        exp = button("+  Wydatek", "primary", "Nowy wydatek (Ctrl+N)")
        exp.clicked.connect(lambda: self.open_transaction(None, Kind.EXPENSE))
        head.addWidget(exp)
        return head

    def _build_menu(self) -> None:
        bar = self.menuBar()

        def act(menu, text, slot, shortcut=None):
            a = QAction(text, self)
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            a.triggered.connect(slot)
            menu.addAction(a)
            return a

        m = bar.addMenu("&Plik")
        act(m, "Eksport CSV…", lambda: self.export("csv"), "Ctrl+E")
        act(m, "Kopia zapasowa JSON…", lambda: self.export("json"))
        act(m, "Importuj z pliku…", self.import_file, "Ctrl+O")
        m.addSeparator()
        sw = act(m, "Przełącz na tryb tekstowy", self.switch_mode)
        sw.setEnabled(self.can_switch)
        act(m, "Zakończ", self.close, "Ctrl+Q")

        m = bar.addMenu("&Edycja")
        act(m, "Nowy wydatek", lambda: self.open_transaction(None, Kind.EXPENSE), "Ctrl+N")
        act(m, "Nowy przychód", lambda: self.open_transaction(None, Kind.INCOME), "Ctrl+I")
        self.undo_action = act(m, "Cofnij", self.undo, "Ctrl+Z")
        m.addSeparator()
        act(m, "Szukaj transakcji", self._search, "Ctrl+F")

        m = bar.addMenu("&Widok")
        for n, (key, name, _) in enumerate(SECTIONS, start=1):
            act(m, name, lambda _=False, k=key: self.goto(k), f"Ctrl+{n}")
        m.addSeparator()
        act(m, "Poprzedni miesiąc", lambda: self.ctrl.shift_period(-1), "Alt+Left")
        act(m, "Następny miesiąc", lambda: self.ctrl.shift_period(1), "Alt+Right")
        act(m, "Bieżący miesiąc", self.ctrl.reset_period, "Alt+Home")
        m.addSeparator()
        act(m, "Pobierz kursy walut", lambda: self.pages["currency"].fetch(), "F5")

        m = bar.addMenu("Pomo&c")
        act(m, "Skróty klawiszowe", self.show_help, "F1")
        act(m, "O programie", lambda: self.notify(
            "Skarbonka 2.0: projekt KCK. Wspólna logika dla trybu tekstowego (Textual) "
            "i graficznego (PySide6).", "O programie"))

    def _build_shortcuts(self) -> None:
        QShortcut(QKeySequence("F12"), self, self.switch_mode)

    # ============================================================= nawigacja
    def current_page(self) -> Page:
        return self.stack.currentWidget()

    def show_section(self, key: str) -> None:
        page = self.pages[key]
        if self.stack.currentWidget() is not page:
            self.stack.setCurrentWidget(page)
            page.on_activated()
        row = SECTION_KEYS.index(key)
        if self.nav.currentRow() != row:
            self.nav.blockSignals(True)
            self.nav.setCurrentRow(row)
            self.nav.blockSignals(False)
        self.title_lbl.setText(page.TITLE)
        self.subtitle_lbl.setText(page.SUBTITLE)
        self.ctrl.ui_state[UI_SECTION] = key

    def goto(self, key: str) -> None:
        self.show_section(key)
        self.pages[key].focus_default()

    def _search(self) -> None:
        self.goto("transactions")
        self.pages["transactions"].focus_search()

    # ======================================================= zdarzenia modelu
    def _on_model_event(self, event: Event) -> None:
        if isinstance(event, PeriodChanged) or (
                isinstance(event, SettingsChanged) and "month_start_day" in event.keys):
            self._update_period()
        if isinstance(event, SettingsChanged):
            if "theme" in event.keys:
                self.apply_theme()
            self.pages["settings"].sync_from_settings()
        for page in self.pages.values():
            page.on_model_event(event)
        self._update_undo()

    def apply_theme(self) -> None:
        self.pal = style.palette_for(self.ctrl.settings.theme)
        self._apply_stylesheet()
        for page in self.pages.values():
            page.apply_palette()

    def _update_period(self) -> None:
        self.period_lbl.setText(self.ctrl.period().label)
        self.today_btn.setVisible(self.ctrl.period_offset != 0)

    def _update_undo(self) -> None:
        self.undo_btn.setEnabled(self.ctrl.can_undo)

    # ================================================================ akcje
    def notify(self, text: str, title: str = "", severity: str = "info") -> None:
        self.toast.show_message(text, title, severity)

    def open_transaction(self, tx_id: int | None = None, kind: Kind = Kind.EXPENSE) -> None:
        dlg = TransactionDialog(self.ctrl, tx_id, kind, self)
        if not dlg.exec() or dlg.saved_id is None:
            return
        tx = self.ctrl.get_transaction(dlg.saved_id)
        self.notify(f"{tx.kind.label}: {self.ctrl.fmt_money(tx.amount_cents, tx.currency)}"
                    f"  (Ctrl+Z cofa)", "Zapisano" if tx_id else "Dodano", "success")
        if tx.kind is Kind.EXPENSE:
            warning = self.ctrl.budget_warning(tx.category_id)
            if warning:
                level, text = warning
                QTimer.singleShot(1200, lambda: self.notify(
                    text, "✗ Budżet" if level == "over" else "! Budżet",
                    "error" if level == "over" else "warning"))

    def delete_transaction(self, tx_id: int) -> None:
        tx = self.ctrl.get_transaction(tx_id)
        if tx is None:
            return
        row = self.ctrl.row(tx)
        if self.ctrl.settings.confirm_delete and not confirm(
                self, "Usunąć transakcję?",
                f"{row.date_text}   {row.category_text}\n{row.note}   {row.amount_text}", "Usuń"):
            return
        self.ctrl.delete_transaction(tx_id)
        self.notify("Usunięto transakcję (Ctrl+Z cofa)", "Usunięto")

    def undo(self) -> None:
        label_ = self.ctrl.undo()
        if label_:
            self.notify(f"Cofnięto {label_}", "Cofnij")
        else:
            self.notify("Nie ma nic do cofnięcia", severity="warning")

    def export(self, fmt: str) -> None:
        suggested = self.ctrl.export_path(fmt)
        path, _ = QFileDialog.getSaveFileName(
            self, "Eksport danych", str(suggested),
            "Plik CSV (*.csv)" if fmt == "csv" else "Kopia zapasowa (*.json)")
        if not path:
            return
        try:
            saved, n = self.ctrl.export_data(fmt, Path(path))
        except OSError as exc:
            self.notify(str(exc), "Błąd eksportu", "error")
            return
        self.notify(f"Zapisano {n} transakcji do\n{saved}", "Eksport", "success")

    def import_file(self) -> None:
        start = str(Path(self.ctrl.settings.export_dir).expanduser())
        path, _ = QFileDialog.getOpenFileName(self, "Import danych", start,
                                              "Dane Skarbonki (*.csv *.json)")
        if not path:
            return
        if path.lower().endswith(".json") and not confirm(
                self, "Przywrócić kopię zapasową?",
                "Import JSON zastąpi WSZYSTKIE obecne dane.", "Przywróć"):
            return
        try:
            n = self.ctrl.import_data(path)
        except ValidationError as exc:
            self.notify(str(exc), "Import", "error")
            return
        self.notify(f"Wczytano {n} transakcji", "Import", "success")

    def show_help(self) -> None:
        HelpDialog(self).exec()

    def switch_mode(self) -> None:
        if not self.can_switch:
            self.notify("Tryb tekstowy wymaga uruchomienia aplikacji z terminala.",
                        "Tryb tekstowy", "warning")
            return
        self.next_mode = "tui"
        self.close()

    def closeEvent(self, event) -> None:
        self._unsubscribe()
        super().closeEvent(event)


def ensure_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv[:1])
        app.setApplicationName("Skarbonka")
        font = QFont(app.font())
        font.setPointSize(10)
        app.setFont(font)
    return app


def run_gui(ctrl: AppController, splash: bool = False, can_switch: bool = True) -> str | None:
    """Uruchamia okno i blokuje do jego zamknięcia. Zwraca 'tui' albo None (wyjście)."""
    app = ensure_app()
    window = MainWindow(ctrl, can_switch)
    if splash and ctrl.settings.show_splash:
        intro = SplashWidget(window.pal, ctrl.settings.animations)
        intro.finished.connect(window.show)
        intro.start()
    else:
        window.show()
    app.exec()
    QThreadPool.globalInstance().waitForDone(5000)  # pobieranie kursów nie przeżyje okna
    return window.next_mode
