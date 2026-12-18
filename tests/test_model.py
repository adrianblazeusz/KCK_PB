import json
from datetime import date

import pytest

from skarbonka.model.currency import CurrencyService
from skarbonka.model.entities import Interval, Kind, RecurringRule, TxFilter
from skarbonka.model.money import format_money, parse_amount
from skarbonka.model.services import period_for, RecurringService


@pytest.mark.parametrize("text,cents", [
    ("12", 1200), ("12,5", 1250), ("12.50", 1250), ("1 234,99", 123499), ("7 zł", 700),
])
def test_parse_amount_ok(text, cents):
    assert parse_amount(text) == cents


@pytest.mark.parametrize("text", ["", "abc", "-5", "0", "1,234"])
def test_parse_amount_bad(text):
    with pytest.raises(ValueError):
        parse_amount(text)


def test_format_money():
    assert format_money(123456) == "1 234,56 zł"
    assert format_money(-500, "EUR") == "-5,00 €"
    assert format_money(100, signed=True) == "+1,00 zł"


def test_period_default_month():
    p = period_for(date(2026, 12, 18))
    assert (p.start, p.end) == (date(2026, 12, 1), date(2026, 12, 31))
    assert p.label == "Grudzień 2026"


def test_period_custom_start_day_and_offset():
    p = period_for(date(2026, 12, 5), start_day=10)
    assert (p.start, p.end) == (date(2026, 11, 10), date(2026, 12, 9))
    prev = period_for(date(2026, 1, 15), offset=-1)
    assert (prev.start, prev.end) == (date(2025, 12, 1), date(2025, 12, 31))


def test_filter_text_and_kind(ctrl):
    rows = ctrl.list_transactions(TxFilter(text="czynsz", kind=Kind.EXPENSE))
    assert rows and all("Czynsz" in r.note for r in rows)


def test_recurring_due(repo, ctrl):
    cat = ctrl.categories(Kind.EXPENSE)[0]
    acc = ctrl.accounts()[0]
    repo.add_recurring(RecurringRule(None, Kind.EXPENSE, 1000, "PLN", cat.id, acc.id, "x",
                                     Interval.WEEKLY, date(2026, 12, 1)))
    due = RecurringService(repo).due_transactions(date(2026, 12, 18))
    dates = [t.date for r, t in due if r.note == "x"]
    assert dates == [date(2026, 12, 1), date(2026, 12, 8), date(2026, 12, 15)]


def test_currency_parse_nbp(repo):
    payload = [
        {"effectiveDate": "2026-12-17", "rates": [{"currency": "euro", "code": "EUR", "mid": 4.2}]},
        {"effectiveDate": "2026-12-18", "rates": [{"currency": "euro", "code": "EUR", "mid": 4.3}]},
    ]
    svc = CurrencyService(repo, lambda url: json.dumps(payload).encode())
    rates = svc.download()
    svc.store(rates)
    assert svc.rate("EUR") == 4.3
    assert round(rates[0].change_pct, 2) == 2.38
    assert svc.convert(1000, "EUR", "PLN") == 4300


def test_currency_offline_uses_fallback(repo):
    svc = CurrencyService(repo, lambda url: (_ for _ in ()).throw(OSError()))
    with pytest.raises(OSError):
        svc.download()
    assert svc.rate("EUR") is not None and svc.is_fallback()
