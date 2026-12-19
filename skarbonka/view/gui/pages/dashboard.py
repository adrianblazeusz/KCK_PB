"""Pulpit: karty podsumowania, salda kont, alerty budżetów, ostatnie transakcje, wykres dzienny."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QTableWidget,
    QTableWidgetItem,
)

from ....model.events import (
    BudgetChanged, Event, SettingsChanged, TransactionAdded, TransactionDeleted,
    TransactionUpdated,
)
from ....model.money import format_money
from ..charts import DailyChart
from ..widgets import LEVELS, Card, StatCard, label
from .base import Page

COSMETIC = {"theme", "animations", "show_splash", "confirm_delete", "export_dir",
            "default_currency"}


class DashboardPage(Page):
    TITLE = "Pulpit"
    SUBTITLE = "Podsumowanie wybranego miesiąca"

    def __init__(self, window) -> None:
        super().__init__(window)
        cards = QHBoxLayout()
        cards.setSpacing(14)
        self.card_income = StatCard("▲ Przychody", "success")
        self.card_expense = StatCard("▼ Wydatki", "error")
        self.card_balance = StatCard("= Bilans okresu", "accent")
        for c in (self.card_income, self.card_expense, self.card_balance):
            cards.addWidget(c)
        self.root.addLayout(cards)

        grid = QGridLayout()
        grid.setSpacing(14)
        self.accounts_card = Card("Salda kont")
        self.accounts_lbl = self.accounts_card.add(QLabel())
        self.accounts_lbl.setTextFormat(Qt.RichText)
        self.alerts_card = Card("Budżety wymagające uwagi")
        self.alerts_lbl = self.alerts_card.add(QLabel())
        self.alerts_lbl.setTextFormat(Qt.RichText)
        self.alerts_lbl.setWordWrap(True)
        grid.addWidget(self.accounts_card, 0, 0)
        grid.addWidget(self.alerts_card, 0, 1)

        self.recent_card = Card("Ostatnie transakcje")
        self.recent = QTableWidget(0, 4)
        self.recent.setHorizontalHeaderLabels(["Data", "Kategoria", "Opis", "Kwota"])
        self.recent.verticalHeader().hide()
        self.recent.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.recent.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.recent.setAlternatingRowColors(True)
        self.recent.setShowGrid(False)
        hh = self.recent.horizontalHeader()
        hh.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        hh.setSectionResizeMode(QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        self.recent.doubleClicked.connect(self._recent_open)
        self.recent_card.add(self.recent, 1)
        self.recent_ids: list[int] = []

        self.daily_card = Card("Wydatki dzień po dniu")
        self.daily = DailyChart(self.pal)
        self.daily_card.add(self.daily, 1)
        self.daily_caption = self.daily_card.add(label("", "caption"))
        grid.addWidget(self.recent_card, 1, 0)
        grid.addWidget(self.daily_card, 1, 1)
        grid.setRowStretch(1, 1)
        grid.setColumnStretch(0, 3)
        grid.setColumnStretch(1, 2)
        self.root.addLayout(grid, 1)
        self.apply_palette()

    # ---------------------------------------------------------------- dane
    def refresh_all(self, animate: bool = False) -> None:
        self.ctrl_period = self.ctrl.period()
        self._refresh_cards(animate)
        self._refresh_accounts()
        self._refresh_alerts()
        self._refresh_recent()
        self._refresh_daily()

    def on_model_event(self, event: Event) -> None:
        if isinstance(event, (TransactionAdded, TransactionUpdated, TransactionDeleted)):
            txs = [event.old, event.new] if isinstance(event, TransactionUpdated) else [event.tx]
            period = self.ctrl.period()
            if any(period.contains(t.date) for t in txs):
                self._refresh_cards(animate=True)
                self._refresh_alerts()
                self._refresh_daily()
            self._refresh_accounts()
            self._refresh_recent()
        elif isinstance(event, BudgetChanged):
            self._refresh_alerts()
        elif isinstance(event, SettingsChanged) and set(event.keys) <= COSMETIC:
            pass  # kolory obsługuje apply_palette
        else:
            self.refresh_all()

    def apply_palette(self) -> None:
        p = self.pal
        self.card_income.set_color(p.success)
        self.card_expense.set_color(p.error)
        self.card_balance.set_color(p.accent)
        self.daily.apply_palette(p)
        if self.ctrl_ready():
            self._refresh_accounts()
            self._refresh_alerts()
            self.recent_ids = []
            self._refresh_recent()

    def ctrl_ready(self) -> bool:
        return hasattr(self, "ctrl_period")

    def _refresh_cards(self, animate: bool) -> None:
        s = self.ctrl.summary()
        anim = animate and self.ctrl.settings.animations
        self.card_income.set_value(s.income_cents, anim)
        self.card_expense.set_value(s.expense_cents, anim)
        self.card_balance.set_value(s.balance_cents, anim)
        self.card_balance.set_color(self.pal.accent if s.balance_cents >= 0 else self.pal.error)
        self.card_income.caption.setText(self.ctrl.period().label)
        self.card_expense.caption.setText(f"{s.count} transakcji w okresie")
        rate = s.balance_cents / s.income_cents * 100 if s.income_cents else 0
        self.card_balance.caption.setText(
            f"oszczędzasz {rate:.0f}% przychodów" if rate > 0 else "wydatki większe niż przychody")

    def _refresh_accounts(self) -> None:
        rows = []
        for acc, bal in self.ctrl.account_balances():
            rows.append(f"<tr><td style='padding:3px 24px 3px 0'>{acc.name}</td>"
                        f"<td align='right' style='color:{self.money_color(bal)}'>"
                        f"{format_money(bal)}</td></tr>")
        total = self.ctrl.total_balance()
        rows.append(f"<tr><td style='padding-top:8px'><b>Razem</b></td>"
                    f"<td align='right' style='padding-top:8px; color:{self.money_color(total)}'>"
                    f"<b>{format_money(total)}</b></td></tr>")
        self.accounts_lbl.setText(f"<table width='100%'>{''.join(rows)}</table>")

    def _refresh_alerts(self) -> None:
        alerts = self.ctrl.budget_alerts()
        if not alerts:
            self.alerts_lbl.setText(f"<span style='color:{self.pal.success}'>"
                                    f"✓ Wszystkie budżety w normie</span>")
            return
        lines = []
        for st in sorted(alerts, key=lambda s: -s.ratio):
            level = self.ctrl.budget_level(st)
            color = self.pal.error if level == "over" else self.pal.warning
            symbol, word = LEVELS[level]
            lines.append(f"<span style='color:{color}'><b>{symbol}</b></span> "
                         f"{st.category.display}: <b style='color:{color}'>"
                         f"{st.ratio * 100:.0f}%</b> <span style='color:{self.pal.muted}'>"
                         f"({word})</span>")
        self.alerts_lbl.setText("<br>".join(lines))

    def _refresh_recent(self) -> None:
        rows = self.ctrl.recent(12)
        ids = [r.id for r in rows]
        if ids == self.recent_ids:
            return  # widoczny fragment się nie zmienił
        self.recent_ids = ids
        self.recent.setRowCount(len(rows))
        for i, r in enumerate(rows):
            amount = QTableWidgetItem(format_money(r.signed_base_cents, signed=True))
            amount.setForeground(QColor(self.money_color(r.signed_base_cents)))
            amount.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            for col, item in enumerate((QTableWidgetItem(r.date_text),
                                        QTableWidgetItem(r.category_text),
                                        QTableWidgetItem(r.note), amount)):
                item.setData(Qt.UserRole, r.id)
                self.recent.setItem(i, col, item)

    def _refresh_daily(self) -> None:
        data = self.ctrl.daily_expenses()
        period = self.ctrl.period()
        self.daily.set_days(data, period.start)
        span = f"{period.start:%d.%m} do {period.end:%d.%m}"
        if any(data):
            avg = sum(data) / len(data)
            self.daily_caption.setText(f"{span}  ·  średnio {format_money(round(avg))} dziennie"
                                       f"  ·  najwięcej {format_money(max(data))}")
        else:
            self.daily_caption.setText(f"{span}  ·  brak wydatków w tym okresie")

    def _recent_open(self, index) -> None:
        tx_id = self.recent.item(index.row(), 0).data(Qt.UserRole)
        self.window_.open_transaction(tx_id)

    def focus_default(self) -> None:
        self.recent.setFocus()
