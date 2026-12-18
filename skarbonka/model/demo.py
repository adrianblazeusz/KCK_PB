"""Dane startowe: domyślne kategorie, konta oraz przykładowe transakcje."""
from __future__ import annotations

import random
from datetime import date, timedelta

from .entities import Account, Category, Interval, Kind, RecurringRule, Transaction
from .repository import Repository
from .services import add_months

EXPENSE_CATEGORIES = [
    ("Jedzenie", "🍔"), ("Transport", "🚌"), ("Mieszkanie", "🏠"), ("Rozrywka", "🎮"),
    ("Zdrowie", "💊"), ("Zakupy", "🛍"), ("Rachunki", "💡"), ("Edukacja", "📚"),
    ("Inne", "•"),
]
INCOME_CATEGORIES = [("Wynagrodzenie", "💰"), ("Stypendium", "🎓"), ("Prezenty", "🎁"),
                     ("Inne przychody", "•")]


def seed_defaults(repo: Repository) -> None:
    """Minimalny zestaw kategorii i kont (bez transakcji)."""
    for name, icon in EXPENSE_CATEGORIES:
        repo.add_category(Category(None, name, icon, Kind.EXPENSE))
    for name, icon in INCOME_CATEGORIES:
        repo.add_category(Category(None, name, icon, Kind.INCOME))
    repo.add_account(Account(None, "Konto bankowe", 250000))
    repo.add_account(Account(None, "Gotówka", 80000))


def seed_demo(repo: Repository, today: date | None = None, months: int = 6) -> None:
    today = today or date.today()
    seed_defaults(repo)
    cats = {c.name: c.id for c in repo.categories()}
    bank, cash = (a.id for a in repo.accounts())
    rng = random.Random(42)
    txs: list[Transaction] = []

    patterns = [  # (kategoria, notatki, min zł, max zł, razy w miesiącu, konto)
        ("Jedzenie", ["Biedronka", "Lidl", "Pizza z ekipą"], 15, 120, 9, bank),
        ("Jedzenie", ["Żabka", "Stołówka", "Kawa"], 6, 35, 6, cash),
        ("Transport", ["Bilet MPK", "Paliwo", "Bolt"], 4, 180, 5, bank),
        ("Rozrywka", ["Kino", "Steam", "Koncert", "Spotify"], 20, 160, 3, bank),
        ("Zdrowie", ["Apteka", "Dentysta"], 15, 250, 1, bank),
        ("Zakupy", ["Ubrania", "Allegro", "Elektronika"], 30, 400, 2, bank),
        ("Edukacja", ["Książka", "Kurs online", "Ksero"], 10, 150, 1, bank),
    ]
    start = add_months(date(today.year, today.month, 1), -(months - 1))
    month = start
    while month <= today:
        def day(n: int) -> date:
            return min(month + timedelta(days=n), today)
        txs.append(Transaction(None, Kind.INCOME, 520000, "PLN", 1.0, day(9),
                               cats["Wynagrodzenie"], bank, "Wypłata"))
        txs.append(Transaction(None, Kind.INCOME, 80000, "PLN", 1.0, day(14),
                               cats["Stypendium"], bank, "Stypendium rektora"))
        txs.append(Transaction(None, Kind.INCOME, 20000, "PLN", 1.0, day(2),
                               cats["Prezenty"], cash, "Od babci"))
        txs.append(Transaction(None, Kind.EXPENSE, 180000, "PLN", 1.0, day(0),
                               cats["Mieszkanie"], bank, "Czynsz"))
        txs.append(Transaction(None, Kind.EXPENSE, rng.randint(15000, 32000), "PLN", 1.0,
                               day(19), cats["Rachunki"], bank, "Prąd i internet"))
        for cat, notes, lo, hi, times, acc in patterns:
            for _ in range(times):
                d = month + timedelta(days=rng.randint(0, 27))
                if d > today:
                    continue
                txs.append(Transaction(
                    None, Kind.EXPENSE, rng.randint(lo * 100, hi * 100), "PLN", 1.0, d,
                    cats[cat], acc, rng.choice(notes)))
        month = add_months(month, 1)
    txs.append(Transaction(None, Kind.EXPENSE, 4999, "EUR", 4.25, today - timedelta(days=3),
                           cats["Zakupy"], bank, "Zakup w sklepie zagranicznym"))
    repo.add_transactions(sorted(txs, key=lambda t: t.date))

    for name, limit in [("Jedzenie", 100000), ("Transport", 40000), ("Rozrywka", 30000),
                        ("Zakupy", 50000), ("Rachunki", 30000)]:
        repo.set_budget(cats[name], limit)

    nxt = add_months(date(today.year, today.month, 1), 1)
    repo.add_recurring(RecurringRule(None, Kind.EXPENSE, 180000, "PLN", cats["Mieszkanie"],
                                     bank, "Czynsz", Interval.MONTHLY, nxt))
    repo.add_recurring(RecurringRule(None, Kind.EXPENSE, 2399, "PLN", cats["Rozrywka"],
                                     bank, "Spotify", Interval.MONTHLY, nxt + timedelta(days=4)))
