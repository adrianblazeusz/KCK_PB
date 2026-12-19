"""Statystyki: trend miesięczny, struktura wydatków i przychodów, największe wydatki."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QGridLayout, QHBoxLayout, QHeaderView, QTableWidget,
    QScrollArea, QTableWidgetItem, QWidget,
)

from ....model.entities import Kind
from ....model.events import Event, SettingsChanged
from ..charts import DonutChart, TrendChart
from ..widgets import Card, label
from .base import Page


class StatsPage(Page):
    """Wykresy przeliczane tylko wtedy, gdy strona jest widoczna (flaga ``dirty``)."""

    TITLE = "Statystyki"
    SUBTITLE = "Najedź na wykres, aby zobaczyć szczegóły"

    def __init__(self, window) -> None:
        super().__init__(window)
        bar = QHBoxLayout()
        bar.addWidget(label("Zakres trendu:"))
        self.months = QComboBox()
        for n in (3, 6, 12):
            self.months.addItem(f"{n} miesięcy" if n > 4 else f"{n} miesiące", n)
        self.months.setCurrentIndex(1)
        self.months.currentIndexChanged.connect(self.refresh_all)
        bar.addWidget(self.months)
        bar.addStretch(1)
        self.root.addLayout(bar)

        grid = QGridLayout()
        grid.setSpacing(14)
        self.trend_card = Card("Przychody i wydatki w czasie")
        self.trend = TrendChart(self.pal)
        self.trend_card.add(self.trend, 1)
        grid.addWidget(self.trend_card, 0, 0, 1, 2)
        self.exp_card = Card("Struktura wydatków")
        self.exp_chart = DonutChart(self.pal, "Brak wydatków w tym okresie")
        self.exp_card.add(self.exp_chart, 1)
        self.inc_card = Card("Struktura przychodów")
        self.inc_chart = DonutChart(self.pal, "Brak przychodów w tym okresie")
        self.inc_card.add(self.inc_chart, 1)
        grid.addWidget(self.exp_card, 1, 0)
        grid.addWidget(self.inc_card, 1, 1)
        self.top_card = Card("5 największych wydatków okresu")
        self.top = QTableWidget(0, 4)
        self.top.setHorizontalHeaderLabels(["Data", "Kategoria", "Opis", "Kwota"])
        self.top.verticalHeader().hide()
        self.top.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.top.setShowGrid(False)
        self.top.setFixedHeight(210)
        hh = self.top.horizontalHeader()
        hh.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        hh.setSectionResizeMode(QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        self.top_card.add(self.top)
        grid.addWidget(self.top_card, 2, 0, 1, 2)
        # wykresy potrzebują miejsca: na małym oknie strona się przewija, zamiast je ściskać
        self.trend.setMinimumHeight(300)
        self.exp_chart.setMinimumHeight(260)
        self.inc_chart.setMinimumHeight(260)
        grid.setRowStretch(0, 3)
        grid.setRowStretch(1, 3)
        body = QWidget()
        body.setLayout(grid)
        grid.setContentsMargins(0, 0, 8, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setWidget(body)
        self.root.addWidget(scroll, 1)

    def refresh_all(self) -> None:
        anim = self.ctrl.settings.animations
        for chart in (self.trend, self.exp_chart, self.inc_chart):
            chart.set_animated(anim)
        points = self.ctrl.trend(self.months.currentData())
        self.trend.set_points([p.label for p in points], [p.income_cents for p in points],
                              [p.expense_cents for p in points])
        label_ = self.ctrl.period().label
        self.exp_card.title.setText(f"Struktura wydatków: {label_}")
        self.inc_card.title.setText(f"Struktura przychodów: {label_}")
        self.exp_chart.set_items([(c.display, v) for c, v in self.ctrl.by_category(Kind.EXPENSE)])
        greens = ["#5FD068", "#3EC27A", "#2BB3C0", "#9BE15D", "#00A86B"]
        self.inc_chart.set_items([(c.display, v) for c, v in self.ctrl.by_category(Kind.INCOME)],
                                 greens)
        rows = self.ctrl.top_expenses(5)
        self.top.setRowCount(len(rows))
        for i, r in enumerate(rows):
            amount = QTableWidgetItem(r.amount_text)
            amount.setForeground(QColor(self.pal.error))
            amount.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            for col, item in enumerate((QTableWidgetItem(r.date_text),
                                        QTableWidgetItem(r.category_text),
                                        QTableWidgetItem(r.note), amount)):
                self.top.setItem(i, col, item)

    def on_model_event(self, event: Event) -> None:
        if isinstance(event, SettingsChanged) and not (
                {"month_start_day", "date_format", "animations"} & set(event.keys)):
            return
        self.mark_dirty()

    def apply_palette(self) -> None:
        for chart in (self.trend, self.exp_chart, self.inc_chart):
            chart.apply_palette(self.pal)
        self.exp_chart.items = []
        self.inc_chart.items = []
        self.mark_dirty()

    def focus_default(self) -> None:
        self.months.setFocus()
