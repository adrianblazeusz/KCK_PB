"""Zdarzenia modelu i prosta szyna zdarzeń (wzorzec Observer).

Kontroler publikuje zdarzenia opisujące *co dokładnie* się zmieniło
(np. identyfikator transakcji), dzięki czemu widok (tekstowy lub graficzny)
może odświeżyć tylko te elementy, których zmiana dotyczy.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Callable

from .entities import Transaction


class Event:
    """Klasa bazowa wszystkich zdarzeń."""


@dataclass
class TransactionAdded(Event):
    tx: Transaction


@dataclass
class TransactionUpdated(Event):
    old: Transaction
    new: Transaction


@dataclass
class TransactionDeleted(Event):
    tx: Transaction


@dataclass
class BudgetChanged(Event):
    category_id: int


@dataclass
class CategoriesChanged(Event):
    pass


@dataclass
class AccountsChanged(Event):
    pass


@dataclass
class RecurringChanged(Event):
    pass


@dataclass
class RatesUpdated(Event):
    online: bool


@dataclass
class SettingsChanged(Event):
    keys: tuple[str, ...]


@dataclass
class PeriodChanged(Event):
    pass


@dataclass
class DataReloaded(Event):
    """Duża zmiana (import, reset): widoki przeładowują całe dane."""


Handler = Callable[[Event], None]


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[type, list[Handler]] = defaultdict(list)

    def subscribe(self, handler: Handler, event_type: type = Event) -> Callable[[], None]:
        """Rejestruje obserwatora. Zwraca funkcję, która go wyrejestrowuje."""
        self._handlers[event_type].append(handler)

        def unsubscribe() -> None:
            if handler in self._handlers[event_type]:
                self._handlers[event_type].remove(handler)

        return unsubscribe

    def publish(self, event: Event) -> None:
        for event_type, handlers in list(self._handlers.items()):
            if isinstance(event, event_type):
                for handler in list(handlers):
                    handler(event)
