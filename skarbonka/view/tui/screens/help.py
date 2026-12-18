"""Ekran pomocy ze skrótami klawiszowymi."""
from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Markdown

HELP = """
# Skarbonka: pomoc

## Nawigacja
| Klawisz | Działanie |
|---|---|
| `↑` `↓` | poruszanie się po menu, listach i tabelach |
| `Enter` / `→` | wejście do wybranej sekcji |
| `Esc` | powrót do menu bocznego / zamknięcie okna |
| `1` ... `6` | szybki skok do sekcji |
| `Tab` / `Shift+Tab` | następne / poprzednie pole |
| `Ctrl+P` | paleta poleceń (wyszukiwanie wszystkich akcji) |
| `F1` / `?` | ta pomoc |
| `Ctrl+Q` | wyjście |

## Transakcje
| Klawisz | Działanie |
|---|---|
| `a` | dodaj wydatek (działa z każdej sekcji) |
| `i` | dodaj przychód |
| `Enter` / `e` | edytuj zaznaczoną transakcję |
| `Delete` / `d` | usuń zaznaczoną transakcję |
| `Ctrl+Z` | cofnij ostatnią zmianę |
| `/` | szukaj |
| `s` | zmień kolumnę sortowania (lub kliknij nagłówek) |
| `x` | wyczyść filtry |

## Okres rozliczeniowy
| Klawisz | Działanie |
|---|---|
| `[` / `]` | poprzedni / następny miesiąc |
| `0` | wróć do bieżącego miesiąca |

## Formularz transakcji
* Kwotę wpisz z przecinkiem lub kropką, np. `12,50`.
* Datę można wpisać skrótem: `dziś`, `wczoraj`, `-3` (3 dni temu) lub `18.12`.
* `Ctrl+T` przełącza wydatek/przychód, `Enter` zapisuje.
* Błędy pojawiają się pod polem już w trakcie pisania.

## Kolory i symbole
* ▲ zielony: przychód, ▼ czerwony: wydatek.
* Budżet: ✓ w normie, ! blisko limitu, ✗ przekroczony (symbol zawsze obok koloru).
* ↻ oznacza transakcję cykliczną.
"""


class HelpScreen(ModalScreen[None]):
    BINDINGS = [Binding("escape,f1,question_mark,q", "dismiss", "Zamknij")]

    def compose(self) -> ComposeResult:
        with VerticalScroll(classes="dialog wide help"):
            yield Markdown(HELP)

    def action_dismiss(self, result=None) -> None:
        self.dismiss(None)
