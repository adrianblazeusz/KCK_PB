from datetime import date

import pytest

from skarbonka.controller import AppController
from skarbonka.model.currency import CurrencyService
from skarbonka.model.events import EventBus
from skarbonka.model.repository import Repository

TODAY = date(2026, 12, 18)


def offline_fetcher(url: str) -> bytes:
    raise OSError("brak sieci (test)")


@pytest.fixture
def repo():
    r = Repository(":memory:")
    yield r
    r.close()


@pytest.fixture
def events():
    return []


@pytest.fixture
def ctrl(repo, events):
    bus = EventBus()
    bus.subscribe(events.append)
    c = AppController(repo, bus=bus, currency=CurrencyService(repo, offline_fetcher),
                      today=lambda: TODAY)
    c.bootstrap(demo=True)
    events.clear()
    return c
