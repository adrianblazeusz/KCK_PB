"""Pasek budżetu: jeden wiersz na kategorię, odświeżany niezależnie od reszty widoku."""
from __future__ import annotations

from rich.cells import cell_len
from rich.text import Text
from textual.reactive import reactive
from textual.widget import Widget

from ....model.money import format_amount
from .charts import hbar

LEVEL_STYLE = {"ok": ("$success", "✓", "w normie"),
               "warn": ("$warning", "!", "blisko limitu"),
               "over": ("$error", "✗", "przekroczony")}

LABEL_W = 20
STATUS_W = 22


def pad_cells(text: str, width: int) -> str:
    """Dopełnia spacjami do szerokości w komórkach terminala (emoji zajmują 2)."""
    while cell_len(text) > width:
        text = text[:-1]
    return text + " " * (width - cell_len(text))


class BudgetBar(Widget, can_focus=True):
    DEFAULT_CSS = """
    BudgetBar { height: 2; padding: 0 1; margin-bottom: 1; }
    BudgetBar:focus { background: $boost; }
    """

    spent: reactive[int] = reactive(0)
    limit: reactive[int | None] = reactive(None)
    level: reactive[str] = reactive("ok")

    def __init__(self, category_id: int, label: str, **kw) -> None:
        super().__init__(id=f"budget-{category_id}", **kw)
        self.category_id = category_id
        self.label = label

    def set_values(self, spent: int, limit: int | None, level: str) -> None:
        """Ustawia wartości naraz; Textual przerysuje tylko ten jeden widget."""
        self.spent, self.limit, self.level = spent, limit, level

    def _color(self, var: str) -> str:
        return self.app.theme_variables.get(var.lstrip("$"), "white")

    def render(self) -> Text:
        w = max(40, self.size.width or 80)
        out = Text()
        marker = "▶ " if self.has_focus else "  "
        out.append(marker, self._color("primary"))
        out.append(pad_cells(self.label, LABEL_W), "bold")
        indent = " " * (LABEL_W + 2)
        if self.limit is None:
            out.append(f"wydano {format_amount(self.spent)} zł, brak limitu", "dim")
            out.append("\n" + indent + "Enter: ustaw limit", "dim italic")
            return out
        color_var, symbol, word = LEVEL_STYLE[self.level]
        color = self._color(color_var)
        ratio = self.spent / self.limit if self.limit else 0
        bar_w = max(10, w - LABEL_W - 2 - STATUS_W)
        filled = hbar(min(ratio, 1.0), 1.0, bar_w)
        out.append(filled, color)
        out.append("█" * (bar_w - len(filled)), self._color("panel"))
        out.append(f" {ratio * 100:4.0f}% ", f"bold {color}")
        out.append(f"{symbol} {word}", color)
        remaining = self.limit - self.spent
        rest = (f"zostało {format_amount(remaining)} zł" if remaining >= 0
                else f"ponad limit o {format_amount(-remaining)} zł")
        out.append("\n" + indent)
        out.append(f"{format_amount(self.spent)} / {format_amount(self.limit)} zł  ·  {rest}",
                   "dim")
        return out

    def on_focus(self) -> None:
        self.refresh()

    def on_blur(self) -> None:
        self.refresh()
