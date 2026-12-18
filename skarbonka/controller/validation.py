"""Walidacja danych wejściowych (niezależna od interfejsu)."""
from __future__ import annotations

from datetime import date, datetime, timedelta

from ..model.money import parse_amount

DATE_FORMATS = {
    "%d.%m.%Y": "DD.MM.RRRR",
    "%Y-%m-%d": "RRRR-MM-DD",
    "%d/%m/%Y": "DD/MM/RRRR",
}


class ValidationError(Exception):
    """Błędy walidacji przypisane do pól formularza."""

    def __init__(self, errors: dict[str, str]) -> None:
        super().__init__("; ".join(errors.values()))
        self.errors = errors


def parse_date(text: str, fmt: str, today: date) -> date:
    """Akceptuje format z ustawień, ISO oraz skróty: dziś, wczoraj, -N (dni temu)."""
    t = text.strip().lower()
    if t in ("", "dziś", "dzis", "d", "today"):
        return today
    if t in ("wczoraj", "w"):
        return today - timedelta(days=1)
    if t.lstrip("-").isdigit() and t.startswith("-"):
        return today - timedelta(days=int(t[1:]))
    for f in (fmt, "%Y-%m-%d", "%d.%m.%Y", "%d.%m"):
        try:
            parsed = datetime.strptime(t, f).date()
        except ValueError:
            continue
        if f == "%d.%m":
            parsed = parsed.replace(year=today.year)
        return parsed
    raise ValueError(f"Nieznana data, użyj {DATE_FORMATS.get(fmt, fmt)} lub 'wczoraj'")


def check_amount(text: str) -> str | None:
    try:
        parse_amount(text)
    except ValueError as exc:
        return str(exc)
    return None


def check_date(text: str, fmt: str, today: date) -> str | None:
    try:
        d = parse_date(text, fmt, today)
    except ValueError as exc:
        return str(exc)
    if d > today + timedelta(days=366):
        return "Data zbyt odległa w przyszłości"
    if d.year < 2000:
        return "Data sprzed 2000 roku"
    return None
