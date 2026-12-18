"""Budżety miesięczne: jeden pasek na kategorię wydatków.

Zmiana transakcji odświeża wyłącznie pasek jej kategorii i linię podsumowania.
"""
from __future__ import annotations

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.widgets import Label

from ....controller import ValidationError
from ....model.entities import Kind, Transaction
from ....model.events import (
    BudgetChanged, Event, SettingsChanged, TransactionAdded, TransactionDeleted,
    TransactionUpdated,
)
from ....model.money import amount_input_text, format_amount
from ..screens import FieldSpec, FieldsScreen, FormSpec
from ..widgets import BudgetBar
from .base import Pane


class BudgetsPane(Pane):
    TITLE = "Budżety"

    BINDINGS = [
        Binding("up,k", "move(-1)", "Wyżej", show=False),
        Binding("down,j", "move(1)", "Niżej", show=False),
        Binding("enter,e", "edit", "Ustaw limit"),
        Binding("d,delete", "remove", "Usuń limit"),
    ]

    def compose(self) -> ComposeResult:
        yield Label("", id="budget-summary")
        yield VerticalScroll(id="budget-list")
        yield Label("↑↓ wybór · Enter ustaw limit · Delete usuń limit · [ ] zmiana miesiąca",
                    classes="hint")

    # ----------------------------------------------------- pełne odświeżenie
    def refresh_all(self) -> None:
        """Gdy zestaw kategorii jest ten sam (np. zmiana miesiąca), aktualizuje
        tylko wartości istniejących pasków. Przebudowa tylko po zmianie kategorii."""
        wanted = [c.id for c in self.ctrl.categories(Kind.EXPENSE)]
        existing = [b.category_id for b in self.query(BudgetBar)]
        if wanted == existing:
            for bar in self.query(BudgetBar):
                self._update_bar(bar.category_id, bar)
            self._update_summary()
        else:
            self.run_worker(self._rebuild(), exclusive=True, group="budget-rebuild")

    async def _rebuild(self) -> None:
        container = self.query_one("#budget-list", VerticalScroll)
        focused = self.app.focused
        focused_id = focused.category_id if isinstance(focused, BudgetBar) else None
        await container.remove_children()
        bars = [BudgetBar(c.id, c.display) for c in self.ctrl.categories(Kind.EXPENSE)]
        await container.mount_all(bars)
        for bar in bars:
            self._update_bar(bar.category_id, bar)
        self._update_summary()
        if focused_id is not None:
            self._focus_category(focused_id)

    def _focus_category(self, cat_id: int) -> None:
        q = self.query(f"#budget-{cat_id}")
        if q:
            q.first().focus()

    # ----------------------------------------------- aktualizacje punktowe
    def on_model_event(self, event: Event) -> None:
        if isinstance(event, (TransactionAdded, TransactionDeleted)):
            self._tx_changed(event.tx)
        elif isinstance(event, TransactionUpdated):
            self._tx_changed(event.old)
            if event.new.category_id != event.old.category_id:
                self._tx_changed(event.new)
        elif isinstance(event, BudgetChanged):
            self._update_bar(event.category_id)
            self._update_summary()
        elif isinstance(event, SettingsChanged) and "budget_warn_pct" not in event.keys \
                and "month_start_day" not in event.keys:
            if "theme" in event.keys:
                for bar in self.query(BudgetBar):
                    bar.refresh()
        else:
            self.refresh_all()

    def _tx_changed(self, tx: Transaction) -> None:
        if tx.kind is Kind.EXPENSE:  # przychody nie mają pasków budżetu
            self._update_bar(tx.category_id)
            self._update_summary()

    def _update_bar(self, cat_id: int, bar: BudgetBar | None = None) -> None:
        if bar is None:
            q = self.query(f"#budget-{cat_id}")
            if not q:
                return
            bar = q.first(BudgetBar)
        status = self.ctrl.budget_status(cat_id)
        if status:
            s = status[0]
            bar.set_values(s.spent_cents, s.limit_cents, self.ctrl.budget_level(s))
        else:
            spent = dict((c.id, v) for c, v in self.ctrl.by_category(Kind.EXPENSE))
            bar.set_values(spent.get(cat_id, 0), None, "ok")

    def _update_summary(self) -> None:
        statuses = self.ctrl.budget_status()
        limit = sum(s.limit_cents for s in statuses)
        spent = sum(s.spent_cents for s in statuses)
        over = sum(1 for s in statuses if self.ctrl.budget_level(s) == "over")
        t = Text()
        t.append(f"{self.ctrl.period().label}  ", "bold")
        t.append(f"wydano {format_amount(spent)} z {format_amount(limit)} zł zaplanowanych")
        if limit:
            t.append(f"  ({spent / limit * 100:.0f}%)", "dim")
        if over:
            t.append(f"   ✗ przekroczone: {over}", f"bold {self.color('error')}")
        self.query_one("#budget-summary", Label).update(t)

    # ------------------------------------------------------------ actions
    def action_move(self, delta: int) -> None:
        bars = list(self.query(BudgetBar))
        if not bars:
            return
        focused = self.app.focused
        idx = bars.index(focused) if focused in bars else -1
        target = bars[max(0, min(len(bars) - 1, idx + delta))]
        target.focus()
        target.scroll_visible()

    def _selected(self) -> BudgetBar | None:
        focused = self.app.focused
        return focused if isinstance(focused, BudgetBar) else None

    def action_edit(self) -> None:
        bar = self._selected()
        if bar is None:
            return
        cat = self.ctrl.category(bar.category_id)
        current = self.ctrl.budget_limit(bar.category_id)
        spec = FormSpec(
            f"Budżet: {cat.display}",
            [FieldSpec("limit", "Miesięczny limit (zł)",
                       amount_input_text(current) if current else "",
                       placeholder="np. 500", hint="Puste lub 0 usuwa limit")],
            description=f"Wydano w tym okresie: {format_amount(bar.spent)} zł")

        def save(values: dict) -> None:
            try:
                self.ctrl.set_budget(bar.category_id, values["limit"])
            except ValueError as exc:
                raise ValidationError({"limit": str(exc)}) from exc

        def done(result) -> None:
            if result:
                self.app.notify(f"Zapisano budżet: {cat.name}", title="Budżet")
            self._focus_category(bar.category_id)

        self.app.push_screen(FieldsScreen(spec, save), done)

    def action_remove(self) -> None:
        bar = self._selected()
        if bar is not None and bar.limit is not None:
            self.ctrl.set_budget(bar.category_id, "")
            self.app.notify("Usunięto limit (Ctrl+Z cofa)", title="Budżet")

    def focus_default(self) -> None:
        bars = list(self.query(BudgetBar))
        if bars:
            bars[0].focus()
