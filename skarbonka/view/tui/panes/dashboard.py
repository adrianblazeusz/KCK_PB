"""Pulpit: podsumowanie okresu, salda kont, alerty budżetowe, ostatnie transakcje."""
from __future__ import annotations

from datetime import timedelta

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import DataTable, Label, Sparkline, Static

from ....model.events import (
    BudgetChanged, Event, SettingsChanged, TransactionAdded, TransactionDeleted,
    TransactionUpdated,
)
from ..widgets import StatCard
from ..widgets.budget_bar import LEVEL_STYLE
from .base import Pane


class DashboardPane(Pane):
    TITLE = "Pulpit"

    def compose(self) -> ComposeResult:
        with Horizontal(id="cards"):
            yield StatCard("▲ Przychody", id="card-income", classes="income")
            yield StatCard("▼ Wydatki", id="card-expense", classes="expense")
            yield StatCard("= Bilans okresu", id="card-balance", classes="balance")
        with Horizontal(classes="dash-row"):
            with Vertical(classes="panel", id="accounts-panel"):
                yield Label("Salda kont", classes="panel-title")
                yield Static(id="accounts")
            with Vertical(classes="panel", id="alerts-panel"):
                yield Label("Budżety wymagające uwagi", classes="panel-title")
                yield Static(id="alerts")
        with Horizontal(classes="dash-row grow"):
            with Vertical(classes="panel grow", id="recent-panel"):
                yield Label("Ostatnie transakcje", classes="panel-title")
                yield DataTable(id="recent", cursor_type="row", zebra_stripes=True)
            with Vertical(classes="panel", id="spark-panel"):
                yield Label("Wydatki dzień po dniu", classes="panel-title")
                yield Sparkline([], id="spark")
                yield Label("", id="spark-caption")

    def on_mount(self) -> None:
        table = self.query_one("#recent", DataTable)
        table.add_column("Data", key="date")
        table.add_column("Kategoria", key="cat")
        table.add_column("Opis", key="note")
        table.add_column("Kwota", key="amount")
        super().on_mount()

    # --------------------------------------------------- pełne odświeżenie
    def refresh_all(self, animate: bool = False) -> None:
        self._refresh_cards(animate)
        self._refresh_accounts()
        self._refresh_alerts()
        self._refresh_recent()
        self._refresh_spark()

    # ------------------------------------------- odświeżanie fragmentaryczne
    def on_model_event(self, event: Event) -> None:
        if isinstance(event, (TransactionAdded, TransactionUpdated, TransactionDeleted)):
            txs = [event.tx] if not isinstance(event, TransactionUpdated) else [event.old, event.new]
            period = self.ctrl.period()
            if any(period.contains(t.date) for t in txs):
                self._refresh_cards(animate=True)
                self._refresh_alerts()
                self._refresh_spark()
            self._refresh_accounts()
            self._refresh_recent()
        elif isinstance(event, BudgetChanged):
            self._refresh_alerts()
        elif isinstance(event, SettingsChanged) and set(event.keys) <= {"theme", "animations",
                                                                        "show_splash",
                                                                        "confirm_delete",
                                                                        "export_dir",
                                                                        "default_currency"}:
            if "theme" in event.keys:
                self._refresh_recent()
                self._refresh_alerts()
        else:
            self.refresh_all()

    def _refresh_cards(self, animate: bool) -> None:
        s = self.ctrl.summary()
        self.query_one("#card-income", StatCard).set_value(s.income_cents, animate)
        self.query_one("#card-expense", StatCard).set_value(s.expense_cents, animate)
        self.query_one("#card-balance", StatCard).set_value(s.balance_cents, animate)
        self.query_one("#card-income", StatCard).set_caption(f"zł · {self.ctrl.period().label}")
        self.query_one("#card-expense", StatCard).set_caption(f"zł · {s.count} transakcji")
        rate = s.balance_cents / s.income_cents * 100 if s.income_cents else 0
        self.query_one("#card-balance", StatCard).set_caption(
            f"zł · oszczędzasz {rate:.0f}%" if rate > 0 else "zł · wydatki > przychody")

    def _refresh_accounts(self) -> None:
        out = Text()
        width = max((len(a.name) for a, _ in self.ctrl.account_balances()), default=10) + 2
        for acc, bal in self.ctrl.account_balances():
            out.append(f"{acc.name:<{width}}")
            out.append_text(self.money_text(bal, signed=False))
            out.append("\n")
        out.append("─" * (width + 14) + "\n", "dim")
        out.append(f"{'Razem':<{width}}", "bold")
        total = self.money_text(self.ctrl.total_balance(), signed=False)
        total.stylize("bold")
        out.append_text(total)
        self.query_one("#accounts", Static).update(out)

    def _refresh_alerts(self) -> None:
        alerts = self.ctrl.budget_alerts()
        if not alerts:
            self.query_one("#alerts", Static).update(
                Text("✓ Wszystkie budżety w normie", style=self.color("success")))
            return
        out = Text()
        for st in sorted(alerts, key=lambda s: -s.ratio):
            var, symbol, word = LEVEL_STYLE[self.ctrl.budget_level(st)]
            color = self.color(var.lstrip("$"))
            out.append(f"{symbol} ", f"bold {color}")
            out.append(f"{st.category.display}: ")
            out.append(f"{st.ratio * 100:.0f}% ", f"bold {color}")
            out.append(f"({word})\n", "dim")
        self.query_one("#alerts", Static).update(out)

    def _refresh_recent(self) -> None:
        table = self.query_one("#recent", DataTable)
        rows = self.ctrl.recent(10)
        wanted = [str(r.id) for r in rows]
        current = [rk.value for rk in table.rows]
        if wanted == current:
            return  # nic się nie zmieniło w widocznym fragmencie
        table.clear()
        for r in rows:
            note = r.note if len(r.note) <= 20 else r.note[:19] + "…"
            amount = self.money_text(r.signed_base_cents)  # zawsze w PLN: krótko
            table.add_row(r.date_text, r.category_text, note, amount, key=str(r.id))

    def _refresh_spark(self) -> None:
        data = self.ctrl.daily_expenses()
        self.query_one("#spark", Sparkline).data = [v / 100 for v in data]
        if any(data):
            avg = sum(data) / len(data)
            peak = max(range(len(data)), key=data.__getitem__)
            peak_day = self.ctrl.period().start + timedelta(days=peak)
            caption = (f"średnio: {self.ctrl.fmt_money(round(avg))} / dzień\n"
                       f"najwięcej: {self.ctrl.fmt_money(data[peak])} ({peak_day:%d.%m})")
        else:
            caption = "brak wydatków w tym okresie"
        self.query_one("#spark-caption", Label).update(caption)
