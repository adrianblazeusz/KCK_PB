"""Kursy walut z API Narodowego Banku Polskiego (https://api.nbp.pl).

Kursy są zapisywane w SQLite, dzięki czemu aplikacja działa także offline.
"""
from __future__ import annotations

import json
import urllib.request
from typing import Callable

from .entities import Rate
from .repository import Repository

NBP_URL = "https://api.nbp.pl/api/exchangerates/tables/A/last/2/?format=json"
FAVOURITES = ("EUR", "USD", "GBP", "CHF")

# Przybliżone wartości używane tylko, gdy nigdy nie udało się pobrać kursów.
FALLBACK = [
    Rate("EUR", "euro", 4.25, None, "brak danych", "fallback"),
    Rate("USD", "dolar amerykański", 3.95, None, "brak danych", "fallback"),
    Rate("GBP", "funt szterling", 5.05, None, "brak danych", "fallback"),
    Rate("CHF", "frank szwajcarski", 4.50, None, "brak danych", "fallback"),
]

Fetcher = Callable[[str], bytes]


def _http_get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"Accept": "application/json",
                                               "User-Agent": "skarbonka/1.0"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        return resp.read()


class CurrencyService:
    def __init__(self, repo: Repository, fetcher: Fetcher = _http_get) -> None:
        self.repo = repo
        self.fetcher = fetcher
        if not self.repo.rates():
            self.repo.save_rates(FALLBACK)

    def rates(self) -> list[Rate]:
        rates = self.repo.rates()
        fav = [r for r in rates if r.code in FAVOURITES]
        rest = [r for r in rates if r.code not in FAVOURITES]
        fav.sort(key=lambda r: FAVOURITES.index(r.code))
        return fav + rest

    def rate(self, code: str) -> float | None:
        if code == "PLN":
            return 1.0
        for r in self.repo.rates():
            if r.code == code:
                return r.mid
        return None

    def codes(self) -> list[str]:
        return ["PLN"] + [r.code for r in self.rates()]

    def download(self) -> list[Rate]:
        """Pobiera kursy z sieci bez zapisu (bezpieczne w osobnym wątku).

        Rzuca ``OSError``/``ValueError`` przy braku sieci lub złej odpowiedzi.
        """
        data = json.loads(self.fetcher(NBP_URL))
        if not isinstance(data, list) or not data:
            raise ValueError("Nieoczekiwana odpowiedź NBP")
        latest = data[-1]
        prev = {r["code"]: r["mid"] for r in data[0]["rates"]} if len(data) > 1 else {}
        return [Rate(r["code"], r["currency"], float(r["mid"]), prev.get(r["code"]),
                     latest["effectiveDate"], "nbp") for r in latest["rates"]]

    def store(self, rates: list[Rate]) -> None:
        self.repo.save_rates(rates)

    def is_fallback(self) -> bool:
        return all(r.source == "fallback" for r in self.repo.rates())

    def convert(self, cents: int, src: str, dst: str) -> int | None:
        rs, rd = self.rate(src), self.rate(dst)
        if rs is None or rd is None:
            return None
        return round(cents * rs / rd)
