"""Elementy wspólne dla wszystkich widoków (tekstowego i graficznego).

Nie zależą od żadnej biblioteki interfejsu: opisują *co* pokazać, a nie *jak*.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# Sekcje aplikacji: (klucz, nazwa, symbol). Ten sam porządek w TUI i GUI.
SECTIONS: list[tuple[str, str, str]] = [
    ("dashboard", "Pulpit", "◈"),
    ("transactions", "Transakcje", "≡"),
    ("budgets", "Budżety", "◔"),
    ("stats", "Statystyki", "▥"),
    ("currency", "Waluty", "¤"),
    ("settings", "Ustawienia", "⚙"),
]
SECTION_KEYS = [key for key, _, _ in SECTIONS]

THEME_NAMES = {
    "skarbonka": "Skarbonka (domyślny)", "skarbonka-kontrast": "Wysoki kontrast",
    "textual-dark": "Ciemny", "textual-light": "Jasny", "nord": "Nord",
    "gruvbox": "Gruvbox", "dracula": "Dracula", "tokyo-night": "Tokyo Night",
    "catppuccin-mocha": "Catppuccin", "solarized-light": "Solarized jasny",
    "monokai": "Monokai",
}

PERIOD_FILTERS = [("Bieżący okres", "cur"), ("Poprzedni okres", "prev"),
                  ("Ostatnie 3 miesiące", "3m"), ("Ten rok", "year"), ("Wszystko", "all")]

# Klucz stanu interfejsu przechowywanego w kontrolerze (przetrwa zmianę trybu).
UI_SECTION = "section"


@dataclass
class FieldSpec:
    key: str
    label: str
    value: Any = ""
    placeholder: str = ""
    options: list[tuple[str, Any]] | None = None   # gdy podane: pole wyboru
    hint: str = ""


@dataclass
class FormSpec:
    title: str
    fields: list[FieldSpec]
    submit_label: str = "Zapisz"
    description: str = ""
    extra: dict = field(default_factory=dict)


def plural_transactions(n: int) -> str:
    if n == 1:
        return "transakcja"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return "transakcje"
    return "transakcji"
