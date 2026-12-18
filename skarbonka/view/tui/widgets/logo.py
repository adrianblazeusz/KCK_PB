"""Grafika ASCII: logo "SKARBONKA" i świnka-skarbonka z animacją wpadającej monety."""
from __future__ import annotations

from rich.text import Text

FONT = {
    "S": [" ███", "█   ", " ██ ", "   █", "███ "],
    "K": ["█  █", "█ █ ", "██  ", "█ █ ", "█  █"],
    "A": [" ██ ", "█  █", "████", "█  █", "█  █"],
    "R": ["███ ", "█  █", "███ ", "█ █ ", "█  █"],
    "B": ["███ ", "█  █", "███ ", "█  █", "███ "],
    "O": [" ██ ", "█  █", "█  █", "█  █", " ██ "],
    "N": ["█  █", "██ █", "█ ██", "█  █", "█  █"],
}

PIG = [
    "        ___▬___         ",
    "   .--'´       `'--.    ",
    "  /  ◕               \\__",
    " ;                    (oo)",
    "  \\                   /‾‾",
    "   `-.____________.-'   ",
    "      |_|      |_|      ",
]
PIG_WIDTH = max(len(line) for line in PIG)
SLOT_COL = 11
COIN_ROWS = 5

GRADIENT = ["#f9d423", "#fbb034", "#ff8c42", "#ff6f61", "#e8508a", "#b84fd0", "#7b6cf6",
            "#4d8ef7", "#2bb3c0"]


def big_text(word: str = "SKARBONKA") -> list[str]:
    rows = [""] * 5
    for ch in word:
        glyph = FONT[ch]
        for i in range(5):
            rows[i] += glyph[i] + " "
    return rows


def title_frame(revealed: int, shift: int = 0) -> Text:
    """Napis z kolorowym gradientem; ``revealed`` liter widocznych, ``shift`` przesuwa kolory."""
    rows = big_text()
    out = Text(justify="center")
    for r, row in enumerate(rows):
        for col, ch in enumerate(row):
            letter = col // 5
            if letter >= revealed or ch == " ":
                out.append(" ")
            else:
                out.append(ch, GRADIENT[(letter + shift) % len(GRADIENT)])
        if r < len(rows) - 1:
            out.append("\n")
    return out


def pig_frame(coin_row: int | None, sparkle: bool = False) -> Text:
    """Świnka z monetą nad otworem (``coin_row`` 0..COIN_ROWS-1) lub bez monety."""
    out = Text(justify="center")
    for r in range(COIN_ROWS):
        line = [" "] * PIG_WIDTH
        if coin_row == r:
            line[SLOT_COL] = "◉"
        if sparkle and r == COIN_ROWS - 1:
            for i, ch in zip(range(SLOT_COL - 4, SLOT_COL + 5), "✦  +1 zł "):
                line[i] = ch
        out.append("".join(line), "bold #f9d423")
        out.append("\n")
    for i, row in enumerate(PIG):
        out.append(row.ljust(PIG_WIDTH), "#ff9eb5" if i else "bold #f9d423")
        if i < len(PIG) - 1:
            out.append("\n")
    return out
