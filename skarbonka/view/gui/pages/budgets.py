"""Budżety: wiersz na kategorię wydatków. Zmiana transakcji aktualizuje tylko jej wiersz."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QScrollArea, QVBoxLayout, QWidget

from ....controller import ValidationError
from ....model.entities import Kind, Transaction
from ....model.events import (
    BudgetChanged, Event, SettingsChanged, TransactionAdded, TransactionDeleted,
    TransactionUpdated,
)
from ....model.money import amount_input_text, format_amount
from ...common import FieldSpec, FormSpec
from ..dialogs import FieldsDialog
from ..widgets import BudgetRow, Card, label
from .base import Page


class BudgetsPage(Page):
    TITLE = "Budżety"
    SUBTITLE = "Miesięczne limity wydatków · Enter lub dwuklik ustawia limit"

    def __init__(self, window) -> None:
        super().__init__(window)
        self.summary_card = Card()
        self.summary = self.summary_card.add(label(""))
        self.summary.setTextFormat(Qt.RichText)
        self.root.addWidget(self.summary_card)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.list_widget = QWidget()
        self.list_layout = QVBoxLayout(self.list_widget)
        self.list_layout.setContentsMargins(0, 0, 8, 0)
        self.list_layout.setSpacing(10)
        self.list_layout.addStretch(1)
        self.scroll.setWidget(self.list_widget)
        self.root.addWidget(self.scroll, 1)
        self.rows: dict[int, BudgetRow] = {}

    # ---------------------------------------------------------------- dane
    def refresh_all(self) -> None:
        wanted = [c.id for c in self.ctrl.categories(Kind.EXPENSE)]
        if wanted != list(self.rows):
            self._rebuild()
        for cat_id in self.rows:
            self._update_row(cat_id)
        self._update_summary()

    def _rebuild(self) -> None:
        for row in self.rows.values():
            row.setParent(None)
            row.deleteLater()
        self.rows = {}
        for i, c in enumerate(self.ctrl.categories(Kind.EXPENSE)):
            row = BudgetRow(c.id, c.display)
            row.edit_requested.connect(self.edit_limit)
            row.remove_requested.connect(self.remove_limit)
            self.list_layout.insertWidget(i, row)
            self.rows[c.id] = row

    def on_model_event(self, event: Event) -> None:
        if isinstance(event, (TransactionAdded, TransactionDeleted)):
            self._tx_changed(event.tx)
        elif isinstance(event, TransactionUpdated):
            self._tx_changed(event.old)
            if event.new.category_id != event.old.category_id:
                self._tx_changed(event.new)
        elif isinstance(event, BudgetChanged):
            self._update_row(event.category_id)
            self._update_summary()
        elif isinstance(event, SettingsChanged) and not (
                {"budget_warn_pct", "month_start_day"} & set(event.keys)):
            return
        else:
            self.refresh_all()

    def apply_palette(self) -> None:
        if self.rows:
            self.refresh_all()

    def _tx_changed(self, tx: Transaction) -> None:
        if tx.kind is Kind.EXPENSE:
            self._update_row(tx.category_id)
            self._update_summary()

    def _update_row(self, cat_id: int) -> None:
        row = self.rows.get(cat_id)
        if row is None:
            return
        status = self.ctrl.budget_status(cat_id)
        if status:
            s = status[0]
            row.set_values(s.spent_cents, s.limit_cents, self.ctrl.budget_level(s), self.colors)
        else:
            spent = {c.id: v for c, v in self.ctrl.by_category(Kind.EXPENSE)}
            row.set_values(spent.get(cat_id, 0), None, "ok", self.colors)

    def _update_summary(self) -> None:
        statuses = self.ctrl.budget_status()
        limit = sum(s.limit_cents for s in statuses)
        spent = sum(s.spent_cents for s in statuses)
        over = sum(1 for s in statuses if self.ctrl.budget_level(s) == "over")
        pct = f" ({spent / limit * 100:.0f}%)" if limit else ""
        text = (f"<span style='font-size:17px'><b>{self.ctrl.period().label}</b></span>"
                f"&nbsp;&nbsp; wydano <b>{format_amount(spent)} zł</b> z "
                f"{format_amount(limit)} zł zaplanowanych{pct}")
        if over:
            text += (f"&nbsp;&nbsp;<span style='color:{self.pal.error}'><b>✗ przekroczone: "
                     f"{over}</b></span>")
        self.summary.setText(text)

    # -------------------------------------------------------------- akcje
    def edit_limit(self, cat_id: int) -> None:
        cat = self.ctrl.category(cat_id)
        current = self.ctrl.budget_limit(cat_id)
        row = self.rows[cat_id]
        spec = FormSpec(f"Budżet: {cat.display}", [
            FieldSpec("limit", "Miesięczny limit (zł)",
                      amount_input_text(current) if current else "", placeholder="np. 500",
                      hint="Puste pole lub 0 usuwa limit")],
            description=f"Wydano w tym okresie: {format_amount(row.spent)} zł")

        def save(values: dict) -> None:
            try:
                self.ctrl.set_budget(cat_id, values["limit"])
            except ValueError as exc:
                raise ValidationError({"limit": str(exc)}) from exc

        if FieldsDialog(spec, save, self).exec():
            self.notify(f"Zapisano budżet: {cat.name}", "Budżet", "success")
        row.setFocus()

    def remove_limit(self, cat_id: int) -> None:
        if self.ctrl.budget_limit(cat_id) is not None:
            self.ctrl.set_budget(cat_id, "")
            self.notify("Usunięto limit (Ctrl+Z cofa)", "Budżet")

    def focus_default(self) -> None:
        if self.rows:
            next(iter(self.rows.values())).setFocus()
