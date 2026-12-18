"""Wykresy rysowane znakami blokowymi Unicode (grafika ASCII/Unicode)."""
from __future__ import annotations

from dataclasses import dataclass

from rich.text import Text
from textual.reactive import reactive
from textual.widget import Widget

from ....model.money import format_amount

H_EIGHTHS = " ▏▎▍▌▋▊▉█"
V_EIGHTHS = " ▁▂▃▄▅▆▇█"


def hbar(value: float, max_value: float, width: int) -> str:
    """Poziomy pasek o rozdzielczości 1/8 znaku."""
    if max_value <= 0 or width <= 0:
        return ""
    units = round(max(0.0, value) / max_value * width * 8)
    full, rest = divmod(units, 8)
    return "█" * full + (H_EIGHTHS[rest] if rest else "")


@dataclass
class BarItem:
    label: str
    value: int
    style: str = "bold"


class HBarChart(Widget):
    """Poziomy wykres słupkowy z etykietami i wartościami."""

    DEFAULT_CSS = "HBarChart { height: auto; }"
    items: reactive[list[BarItem]] = reactive(list, layout=True)

    def __init__(self, empty_text: str = "Brak danych", **kw) -> None:
        super().__init__(**kw)
        self.empty_text = empty_text

    def set_items(self, items: list[BarItem]) -> None:
        self.items = list(items)

    def get_content_height(self, container, viewport, width) -> int:
        return max(1, len(self.items))

    def render(self) -> Text:
        if not self.items:
            return Text(self.empty_text, style="dim italic")
        total = sum(i.value for i in self.items) or 1
        top = max(i.value for i in self.items)
        label_w = min(18, max(len(i.label) for i in self.items) + 1)
        value_w = max(len(format_amount(i.value)) for i in self.items)
        bar_w = max(4, self.size.width - label_w - value_w - 10)
        out = Text()
        for n, item in enumerate(self.items):
            if n:
                out.append("\n")
            out.append(item.label[:label_w - 1].ljust(label_w))
            bar = hbar(item.value, top, bar_w)
            out.append(bar, style=item.style)
            out.append(" " * (bar_w - len(bar) + 1))
            out.append(format_amount(item.value).rjust(value_w), style="bold")
            out.append(f" {item.value / total * 100:3.0f}%", style="dim")
        return out


@dataclass
class ColumnPoint:
    label: str
    a: int     # przychody
    b: int     # wydatki


class ColumnChart(Widget):
    """Pionowy wykres kolumnowy: para kolumn (przychód/wydatek) na miesiąc."""

    DEFAULT_CSS = "ColumnChart { height: 12; }"
    points: reactive[list[ColumnPoint]] = reactive(list)

    def __init__(self, style_a: str = "green", style_b: str = "red", **kw) -> None:
        super().__init__(**kw)
        self.style_a, self.style_b = style_a, style_b

    def set_points(self, points: list[ColumnPoint]) -> None:
        self.points = list(points)

    def render(self) -> Text:
        if not self.points:
            return Text("Brak danych", style="dim italic")
        rows = max(3, self.size.height - 2)
        top = max(max(p.a, p.b) for p in self.points) or 1
        axis_w = len(format_amount(top).split(",")[0]) + 1
        slot = max(7, (self.size.width - axis_w - 2) // len(self.points))
        out = Text()
        for r in range(rows, 0, -1):
            if r == rows:
                out.append(format_amount(top).split(",")[0].rjust(axis_w - 1) + " ", "dim")
            elif r == 1:
                out.append("0".rjust(axis_w - 1) + " ", "dim")
            else:
                out.append(" " * axis_w)
            out.append("│", "dim")
            for p in self.points:
                pad = (slot - 5) // 2
                out.append(" " * pad)
                for val, style in ((p.a, self.style_a), (p.b, self.style_b)):
                    eighths = round(val / top * rows * 8)
                    level = eighths - (r - 1) * 8
                    ch = "█" if level >= 8 else (V_EIGHTHS[level] if level > 0 else " ")
                    out.append(ch * 2, style)
                    out.append(" ")
                out.append(" " * (slot - pad - 6))
            out.append("\n")
        out.append(" " * axis_w + "└" + "─" * (slot * len(self.points)) + "\n", "dim")
        out.append(" " * (axis_w + 1))
        for p in self.points:
            out.append(p.label[:slot].center(slot), "dim")
        return out
