"""Wykresy oparte na module QtCharts.

Tam, gdzie to możliwe, wykres nie jest budowany od nowa: zmieniane są tylko
wartości słupków (``QBarSet.replace``), które faktycznie się zmieniły.
"""
from __future__ import annotations

from PySide6.QtCharts import (
    QBarCategoryAxis, QBarSeries, QBarSet, QChart, QChartView, QPieSeries, QValueAxis,
)
from PySide6.QtCore import QMargins, Qt
from PySide6.QtGui import QColor, QFont, QPainter

from ...model.money import format_amount
from .style import Palette

CATEGORY_COLORS = ["#F9D423", "#FF8C42", "#E8508A", "#B84FD0", "#7B6CF6", "#4D8EF7",
                   "#2BB3C0", "#3EC27A", "#A0A0A0", "#FF6F61"]


class BaseChart(QChartView):
    def __init__(self, palette: Palette, parent=None) -> None:
        self.chart_ = QChart()
        super().__init__(self.chart_, parent)
        self.setRenderHint(QPainter.Antialiasing)
        self.chart_.setMargins(QMargins(4, 4, 4, 4))
        self.chart_.layout().setContentsMargins(0, 0, 0, 0)
        self.chart_.setAnimationOptions(QChart.SeriesAnimations)
        self.chart_.setAnimationDuration(500)
        self.setMinimumHeight(220)
        self.apply_palette(palette)

    def apply_palette(self, p: Palette) -> None:
        self.palette_ = p
        self.chart_.setBackgroundBrush(QColor(p.surface))
        self.chart_.setBackgroundRoundness(0)
        self.chart_.legend().setLabelColor(QColor(p.text))
        self.setStyleSheet(f"background: {p.surface}; border: none;")
        for axis in self.chart_.axes():
            axis.setLabelsColor(QColor(p.muted))
            axis.setGridLineColor(QColor(p.border))
            axis.setLinePenColor(QColor(p.border))

    def set_animated(self, on: bool) -> None:
        self.chart_.setAnimationOptions(QChart.SeriesAnimations if on else QChart.NoAnimation)


class TrendChart(BaseChart):
    """Przychody i wydatki w kolejnych miesiącach (słupki obok siebie)."""

    def __init__(self, palette: Palette, parent=None) -> None:
        self.income = QBarSet("Przychody")
        self.expense = QBarSet("Wydatki")
        self.series = QBarSeries()
        self.series.append(self.income)
        self.series.append(self.expense)
        self.axis_x = QBarCategoryAxis()
        self.axis_y = QValueAxis()
        self.axis_y.setLabelFormat("%.0f")
        super().__init__(palette, parent)
        self.chart_.addSeries(self.series)
        self.chart_.addAxis(self.axis_x, Qt.AlignBottom)
        self.chart_.addAxis(self.axis_y, Qt.AlignLeft)
        self.series.attachAxis(self.axis_x)
        self.series.attachAxis(self.axis_y)
        self.chart_.legend().setAlignment(Qt.AlignTop)
        self.labels: list[str] = []
        self.series.hovered.connect(self._hover)
        self.apply_palette(palette)

    def apply_palette(self, p: Palette) -> None:
        super().apply_palette(p)
        if hasattr(self, "income"):
            self.income.setColor(QColor(p.success))
            self.income.setBorderColor(QColor(p.success))
            self.expense.setColor(QColor(p.error))
            self.expense.setBorderColor(QColor(p.error))

    def set_points(self, labels: list[str], income: list[int], expense: list[int]) -> None:
        if labels != self.labels:
            # inny zakres miesięcy: przebudowa osi i zestawów
            self.labels = labels
            self.income.remove(0, self.income.count())
            self.expense.remove(0, self.expense.count())
            self.income.append([v / 100 for v in income])
            self.expense.append([v / 100 for v in expense])
            self.axis_x.clear()
            self.axis_x.append(labels)
        else:
            # ten sam zakres: aktualizacja wyłącznie zmienionych słupków
            for bar_set, values in ((self.income, income), (self.expense, expense)):
                for i, v in enumerate(values):
                    if abs(bar_set.at(i) - v / 100) > 0.001:
                        bar_set.replace(i, v / 100)
        top = max([*income, *expense, 100]) / 100
        self.axis_y.setRange(0, top * 1.1)
        self.axis_y.applyNiceNumbers()

    def _hover(self, status: bool, index: int, bar_set: QBarSet) -> None:
        if status and 0 <= index < len(self.labels):
            self.setToolTip(f"{bar_set.label()} {self.labels[index]}: "
                            f"{format_amount(round(bar_set.at(index) * 100))} zł")
        else:
            self.setToolTip("")


class DailyChart(BaseChart):
    """Wydatki dzień po dniu w bieżącym okresie."""

    def __init__(self, palette: Palette, parent=None) -> None:
        self.values = QBarSet("Wydatki")
        self.series = QBarSeries()
        self.series.setBarWidth(0.8)
        self.series.append(self.values)
        self.axis_x = QBarCategoryAxis()
        self.axis_y = QValueAxis()
        self.axis_y.setLabelFormat("%.0f")
        super().__init__(palette, parent)
        self.chart_.addSeries(self.series)
        self.chart_.addAxis(self.axis_x, Qt.AlignBottom)
        self.chart_.addAxis(self.axis_y, Qt.AlignLeft)
        self.series.attachAxis(self.axis_x)
        self.series.attachAxis(self.axis_y)
        self.chart_.legend().hide()
        self.count = 0
        self.series.hovered.connect(self._hover)
        self.start_day = None
        self.apply_palette(palette)

    def apply_palette(self, p: Palette) -> None:
        super().apply_palette(p)
        if hasattr(self, "values"):
            self.values.setColor(QColor(p.primary))
            self.values.setBorderColor(QColor(p.primary))

    def set_days(self, values: list[int], start_day) -> None:
        self.start_day = start_day
        if len(values) != self.count:
            self.count = len(values)
            self.values.remove(0, self.values.count())
            self.values.append([v / 100 for v in values])
            self.axis_x.clear()
            # przy ~31 słupkach podpisy się nie mieszczą (Qt skraca je do "..."),
            # dlatego są ukryte; datę i kwotę pokazuje podpowiedź po najechaniu
            self.axis_x.append([str(i + 1) for i in range(len(values))])
            self.axis_x.setLabelsVisible(False)
        else:
            for i, v in enumerate(values):
                if abs(self.values.at(i) - v / 100) > 0.001:
                    self.values.replace(i, v / 100)  # zmienia się tylko jeden dzień
        self.axis_y.setRange(0, max([*values, 100]) / 100 * 1.1)
        self.axis_y.applyNiceNumbers()

    def _hover(self, status: bool, index: int, _set) -> None:
        if status and self.start_day is not None:
            from datetime import timedelta
            day = self.start_day + timedelta(days=index)
            self.setToolTip(f"{day:%d.%m}: {format_amount(round(self.values.at(index) * 100))} zł")
        else:
            self.setToolTip("")


class DonutChart(BaseChart):
    """Wykres pierścieniowy struktury wydatków/przychodów. Wycinek wysuwa się po najechaniu."""

    def __init__(self, palette: Palette, empty_text: str, parent=None) -> None:
        self.series = QPieSeries()
        self.series.setHoleSize(0.55)
        super().__init__(palette, parent)
        self.chart_.addSeries(self.series)
        self.chart_.legend().setAlignment(Qt.AlignRight)
        font = QFont()
        font.setPointSize(9)
        self.chart_.legend().setFont(font)
        self.empty_text = empty_text
        self.series.hovered.connect(self._hover)
        self.items: list[tuple[str, int]] = []

    def set_items(self, items: list[tuple[str, int]], colors: list[str] | None = None) -> None:
        if items == self.items:
            return
        self.items = items
        self.series.clear()
        total = sum(v for _, v in items) or 1
        colors = colors or CATEGORY_COLORS
        for i, (name, value) in enumerate(items):
            sl = self.series.append(f"{name}  {value / total * 100:.0f}%", value / 100)
            sl.setColor(QColor(colors[i % len(colors)]))
            sl.setBorderColor(QColor(self.palette_.surface))
            sl.setLabelColor(QColor(self.palette_.text))
        self.chart_.setTitle("" if items else self.empty_text)
        self.chart_.setTitleBrush(QColor(self.palette_.muted))

    def _hover(self, pie_slice, state: bool) -> None:
        pie_slice.setExploded(state)
        pie_slice.setExplodeDistanceFactor(0.06)
        if state:
            self.setToolTip(f"{pie_slice.label()}: {format_amount(round(pie_slice.value() * 100))} zł")
