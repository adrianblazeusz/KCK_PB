"""Parsowanie i formatowanie kwot (wspólne dla wszystkich widoków)."""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CURRENCY_SYMBOLS = {"PLN": "zł", "EUR": "€", "USD": "$", "GBP": "£", "CHF": "CHF"}

_AMOUNT_RE = re.compile(r"^\d+([.,]\d{1,2})?$")


def parse_amount(text: str) -> int:
    """Zamienia tekst wpisany przez użytkownika na grosze.

    Akceptuje przecinek lub kropkę, spacje jako separator tysięcy oraz
    przyrostek "zł". Rzuca ``ValueError`` z czytelnym komunikatem.
    """
    cleaned = text.strip().lower().replace("zł", "").replace("pln", "")
    cleaned = cleaned.replace(" ", "").replace("\u00a0", "")
    if not cleaned:
        raise ValueError("Podaj kwotę")
    if cleaned.startswith("-"):
        raise ValueError("Kwota musi być dodatnia (typ wybierz osobno)")
    if not _AMOUNT_RE.match(cleaned):
        raise ValueError("Niepoprawny format, np. 12,50")
    try:
        value = Decimal(cleaned.replace(",", "."))
    except InvalidOperation as exc:  # pragma: no cover, regex wyklucza
        raise ValueError("Niepoprawna kwota") from exc
    cents = int((value * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    if cents <= 0:
        raise ValueError("Kwota musi być większa od zera")
    if cents > 100_000_000_00:
        raise ValueError("Kwota jest zbyt duża")
    return cents


def format_amount(cents: int) -> str:
    """1234567 -> '12 345,67'"""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    whole, frac = divmod(cents, 100)
    whole_txt = f"{whole:,}".replace(",", " ")
    return f"{sign}{whole_txt},{frac:02d}"


def format_money(cents: int, currency: str = "PLN", signed: bool = False) -> str:
    symbol = CURRENCY_SYMBOLS.get(currency, currency)
    txt = format_amount(cents)
    if signed and cents > 0:
        txt = "+" + txt
    return f"{txt} {symbol}"


def amount_input_text(cents: int) -> str:
    """Tekst do wstawienia w pole edycji (bez separatora tysięcy)."""
    whole, frac = divmod(abs(cents), 100)
    return f"{whole},{frac:02d}"
