"""Logika biznesowa: okresy rozliczeniowe, statystyki, budżety, transakcje cykliczne."""
from __future__ import annotations

import calendar
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta

from .entities import Category, Interval, Kind, Period, RecurringRule, Transaction
from .repository import Repository

MONTHS_PL = ["styczeń", "luty", "marzec", "kwiecień", "maj", "czerwiec", "lipiec",
             "sierpień", "wrzesień", "październik", "listopad", "grudzień"]
MONTHS_SHORT = ["sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź",
                "lis", "gru"]


def add_months(d: date, months: int) -> date:
    m = d.month - 1 + months
    year, month = d.year + m // 12, m % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def period_for(ref: date, start_day: int = 1, offset: int = 0) -> Period:
    """Okres miesięczny zawierający ``ref``, przesunięty o ``offset`` okresów.

    ``start_day`` pozwala liczyć miesiąc np. od dnia wypłaty (10. -> 10.11 do 9.12).
    """
    start_day = max(1, min(28, start_day))
    if ref.day >= start_day:
        start = date(ref.year, ref.month, start_day)
    else:
        start = add_months(date(ref.year, ref.month, start_day), -1)
    start = add_months(start, offset)
    end = add_months(start, 1) - timedelta(days=1)
    name_month = start if start_day == 1 else end
    label = f"{MONTHS_PL[name_month.month - 1].capitalize()} {name_month.year}"
    if start_day != 1:
        label += f" ({start:%d.%m} do {end:%d.%m})"
    return Period(start, end, label)


@dataclass
class Summary:
    income_cents: int
    expense_cents: int
    count: int

    @property
    def balance_cents(self) -> int:
        return self.income_cents - self.expense_cents


@dataclass
class BudgetStatus:
    category: Category
    limit_cents: int
    spent_cents: int

    @property
    def ratio(self) -> float:
        return self.spent_cents / self.limit_cents if self.limit_cents else 0.0

    @property
    def remaining_cents(self) -> int:
        return self.limit_cents - self.spent_cents


@dataclass
class MonthPoint:
    label: str
    income_cents: int
    expense_cents: int


class StatsService:
    def __init__(self, repo: Repository) -> None:
        self.repo = repo

    def summary(self, period: Period) -> Summary:
        txs = self.repo.transactions(period.start, period.end)
        inc = sum(t.base_cents for t in txs if t.kind is Kind.INCOME)
        exp = sum(t.base_cents for t in txs if t.kind is Kind.EXPENSE)
        return Summary(inc, exp, len(txs))

    def by_category(self, period: Period, kind: Kind = Kind.EXPENSE) -> dict[int, int]:
        out: dict[int, int] = defaultdict(int)
        for t in self.repo.transactions(period.start, period.end):
            if t.kind is kind:
                out[t.category_id] += t.base_cents
        return dict(sorted(out.items(), key=lambda kv: kv[1], reverse=True))

    def daily_expenses(self, period: Period) -> list[int]:
        values = [0] * period.days
        for t in self.repo.transactions(period.start, period.end):
            if t.kind is Kind.EXPENSE:
                values[(t.date - period.start).days] += t.base_cents
        return values

    def trend(self, ref: date, start_day: int, months: int) -> list[MonthPoint]:
        points = []
        for off in range(-(months - 1), 1):
            p = period_for(ref, start_day, off)
            s = self.summary(p)
            month = p.start if start_day == 1 else p.end
            points.append(MonthPoint(f"{MONTHS_SHORT[month.month - 1]} {month:%y}",
                                     s.income_cents, s.expense_cents))
        return points

    def top_expenses(self, period: Period, n: int = 5) -> list[Transaction]:
        txs = [t for t in self.repo.transactions(period.start, period.end)
               if t.kind is Kind.EXPENSE]
        return sorted(txs, key=lambda t: t.base_cents, reverse=True)[:n]

    def account_balances(self) -> dict[int, int]:
        totals = self.repo.account_totals()
        return {a.id: a.initial_cents + totals.get(a.id, 0) for a in self.repo.accounts()}


class BudgetService:
    def __init__(self, repo: Repository) -> None:
        self.repo = repo

    def status(self, period: Period, category_id: int | None = None) -> list[BudgetStatus]:
        cats = {c.id: c for c in self.repo.categories()}
        spent = StatsService(self.repo).by_category(period, Kind.EXPENSE)
        result = []
        for b in self.repo.budgets():
            if category_id is not None and b.category_id != category_id:
                continue
            if b.category_id in cats:
                result.append(BudgetStatus(cats[b.category_id], b.limit_cents,
                                           spent.get(b.category_id, 0)))
        return sorted(result, key=lambda s: s.category.name)


def next_occurrence(d: date, interval: Interval) -> date:
    if interval is Interval.WEEKLY:
        return d + timedelta(days=7)
    if interval is Interval.MONTHLY:
        return add_months(d, 1)
    return add_months(d, 12)


class RecurringService:
    def __init__(self, repo: Repository) -> None:
        self.repo = repo

    def due_transactions(self, today: date) -> list[tuple[RecurringRule, Transaction]]:
        """Wylicza transakcje do zaksięgowania (bez zapisu). Przesuwa ``next_date`` reguł."""
        out = []
        for rule in self.repo.recurring():
            if not rule.active:
                continue
            guard = 0
            while rule.next_date <= today and guard < 400:
                out.append((rule, Transaction(
                    None, rule.kind, rule.amount_cents, rule.currency, 1.0, rule.next_date,
                    rule.category_id, rule.account_id, rule.note, rule.id)))
                rule.next_date = next_occurrence(rule.next_date, rule.interval)
                guard += 1
        return out
