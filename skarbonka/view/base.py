"""Kontrakt między kontrolerem a dowolnym widokiem (tekstowym lub graficznym).

Każdy widok:
  1. otrzymuje gotowy ``AppController`` (wspólny stan i logika),
  2. subskrybuje ``controller.bus`` i reaguje na zdarzenia modelu,
  3. wywołuje wyłącznie publiczne metody kontrolera.

Dzięki temu w zadaniu 2 wystarczy dodać ``view/gui`` implementujący ten protokół,
a przełączenie trybu tekstowy/graficzny polega na podmianie widoku przy tym samym
obiekcie kontrolera (bez utraty danych i stanu, np. wybranego okresu czy historii cofania).
"""
from __future__ import annotations

from typing import Protocol

from ..controller import AppController


class View(Protocol):
    ctrl: AppController

    def run_view(self) -> str | None:
        """Uruchamia pętlę widoku. Może zwrócić nazwę widoku, na który przełączyć."""
        ...
