"""Statystyki: trend miesięczny, struktura wydatków i przychodów, największe wydatki."""
from __future__ import annotations

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Label, Select, Static

from ....model.entities import Kind
from ....model.events import Event, SettingsChanged
from ..widgets import BarItem, ColumnChart, ColumnPoint, HBarChart
from .base import Pane

PALETTE = ["#f9d423", "#ff8c42", "#e8508a", "#b84fd0", "#7b6cf6", "#4d8ef7", "#2bb3c0",
           "#3ec27a", "#a0a0a0"]


class StatsPane(Pane):
    """Wykresy przeliczane są tylko gdy sekcja jest widoczna (flaga ``dirty``)."""

    TITLE = "Statystyki"

    def compose(self) -> ComposeResult:
        with VerticalScroll():
            with Horizontal(classes="toolbar"):
                yield Label("Zakres trendu:", classes="toolbar-label")
                yield Select([("3 miesiące", 3), ("6 miesięcy", 6), ("12 miesięcy", 12)],
                             value=6, allow_blank=False, id="months")
                yield Label("", id="legend")
            with Vertical(classes="panel"):
                yield Label("Przychody i wydatki w czasie", classes="panel-title")
                yield ColumnChart(id="trend")
            with Horizontal(classes="dash-row"):
                with Vertical(classes="panel grow"):
                    yield Label("Wydatki wg kategorii", classes="panel-title", id="cat-title")
                    yield HBarChart("Brak wydatków w tym okresie", id="by-cat")
                with Vertical(classes="panel grow"):
                    yield Label("Przychody wg kategorii", classes="panel-title")
                    yield HBarChart("Brak przychodów w tym okresie", id="by-inc")
            with Vertical(classes="panel"):
                yield Label("Największe wydatki okresu", classes="panel-title")
                yield Static(id="top")

    def refresh_all(self) -> None:
        months = self.query_one("#months", Select).value
        trend = self.ctrl.trend(months)
        self.query_one("#trend", ColumnChart).set_points(
            [ColumnPoint(p.label, p.income_cents, p.expense_cents) for p in trend])
        chart = self.query_one("#trend", ColumnChart)
        chart.style_a, chart.style_b = self.color("success"), self.color("error")
        legend = Text()
        legend.append("  ██", self.color("success"))
        legend.append(" przychody   ")
        legend.append("██", self.color("error"))
        legend.append(" wydatki")
        self.query_one("#legend", Label).update(legend)

        self.query_one("#cat-title", Label).update(f"Wydatki wg kategorii: {self.ctrl.period().label}")
        exp = self.ctrl.by_category(Kind.EXPENSE)
        self.query_one("#by-cat", HBarChart).set_items(
            [BarItem(c.display, v, PALETTE[i % len(PALETTE)]) for i, (c, v) in enumerate(exp)])
        inc = self.ctrl.by_category(Kind.INCOME)
        self.query_one("#by-inc", HBarChart).set_items(
            [BarItem(c.display, v, self.color("success")) for c, v in inc])

        top = Text()
        for i, r in enumerate(self.ctrl.top_expenses(5), start=1):
            top.append(f"{i}. ", "bold")
            top.append(f"{r.date_text}  {r.category_text:<16} {r.note[:28]:<28} ")
            top.append(r.amount_text, self.color("error"))
            top.append("\n")
        self.query_one("#top", Static).update(top or Text("Brak wydatków", style="dim"))

    def on_model_event(self, event: Event) -> None:
        if isinstance(event, SettingsChanged) and not (
                {"theme", "month_start_day", "date_format"} & set(event.keys)):
            return
        self.mark_dirty()

    @on(Select.Changed, "#months")
    def _months(self) -> None:
        if self.is_mounted:
            self.refresh_all()
