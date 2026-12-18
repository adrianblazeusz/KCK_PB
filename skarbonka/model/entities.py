"""Encje domenowe. Czyste dataclasses, bez zależności od interfejsu.

Kwoty przechowujemy jako liczby całkowite w groszach (``*_cents``),
żeby uniknąć błędów zaokrągleń typowych dla float.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date
from enum import Enum


class Kind(str, Enum):
    EXPENSE = "expense"
    INCOME = "income"

    @property
    def label(self) -> str:
        return "Wydatek" if self is Kind.EXPENSE else "Przychód"

    @property
    def sign(self) -> int:
        return -1 if self is Kind.EXPENSE else 1


class Interval(str, Enum):
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"

    @property
    def label(self) -> str:
        return {"weekly": "Co tydzień", "monthly": "Co miesiąc", "yearly": "Co rok"}[self.value]


@dataclass
class Category:
    id: int | None
    name: str
    icon: str
    kind: Kind

    @property
    def display(self) -> str:
        return f"{self.icon} {self.name}"


@dataclass
class Account:
    id: int | None
    name: str
    initial_cents: int = 0


@dataclass
class Transaction:
    id: int | None
    kind: Kind
    amount_cents: int          # kwota w walucie transakcji, zawsze dodatnia
    currency: str
    rate: float                # kurs do PLN w chwili zapisu
    date: date
    category_id: int
    account_id: int
    note: str = ""
    recurring_id: int | None = None

    @property
    def base_cents(self) -> int:
        """Kwota przeliczona na PLN (waluta bazowa)."""
        return round(self.amount_cents * self.rate)

    @property
    def signed_base_cents(self) -> int:
        return self.kind.sign * self.base_cents

    def copy(self, **changes) -> "Transaction":
        return replace(self, **changes)


@dataclass
class Budget:
    category_id: int
    limit_cents: int


@dataclass
class RecurringRule:
    id: int | None
    kind: Kind
    amount_cents: int
    currency: str
    category_id: int
    account_id: int
    note: str
    interval: Interval
    next_date: date
    active: bool = True


@dataclass
class Rate:
    code: str
    name: str
    mid: float
    prev_mid: float | None
    effective_date: str
    source: str = "nbp"        # "nbp" albo "fallback"

    @property
    def change_pct(self) -> float | None:
        if not self.prev_mid:
            return None
        return (self.mid - self.prev_mid) / self.prev_mid * 100


@dataclass
class TxFilter:
    """Kryteria filtrowania listy transakcji."""
    date_from: date | None = None
    date_to: date | None = None
    category_id: int | None = None
    account_id: int | None = None
    kind: Kind | None = None
    text: str = ""
    min_cents: int | None = None
    max_cents: int | None = None

    def matches(self, tx: Transaction, category_name: str = "") -> bool:
        if self.date_from and tx.date < self.date_from:
            return False
        if self.date_to and tx.date > self.date_to:
            return False
        if self.category_id is not None and tx.category_id != self.category_id:
            return False
        if self.account_id is not None and tx.account_id != self.account_id:
            return False
        if self.kind is not None and tx.kind is not self.kind:
            return False
        if self.min_cents is not None and tx.base_cents < self.min_cents:
            return False
        if self.max_cents is not None and tx.base_cents > self.max_cents:
            return False
        if self.text:
            needle = self.text.lower()
            if needle not in tx.note.lower() and needle not in category_name.lower():
                return False
        return True


@dataclass
class Period:
    """Okres rozliczeniowy (np. miesiąc liczony od zadanego dnia)."""
    start: date
    end: date                  # włącznie
    label: str = ""

    def contains(self, d: date) -> bool:
        return self.start <= d <= self.end

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1


@dataclass
class Settings:
    theme: str = "skarbonka"
    default_currency: str = "PLN"
    date_format: str = "%d.%m.%Y"
    month_start_day: int = 1
    animations: bool = True
    show_splash: bool = True
    confirm_delete: bool = True
    budget_warn_pct: int = 80
    export_dir: str = "~/Skarbonka"
    extra: dict = field(default_factory=dict)
