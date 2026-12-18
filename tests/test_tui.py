"""Testy widoku tekstowego (Textual Pilot): nawigacja klawiaturą i odświeżanie punktowe."""
import os
from pathlib import Path

import pytest
from textual.widgets import DataTable, Input

from skarbonka.view.tui.app import SkarbonkaApp
from skarbonka.view.tui.panes import BudgetsPane, TransactionsPane
from skarbonka.view.tui.screens import TransactionForm
from skarbonka.view.tui.widgets import BudgetBar, StatCard

SHOTS = os.environ.get("SKARBONKA_SHOTS")  # katalog na zrzuty ekranu SVG (opcjonalnie)
SIZE = (130, 40)


def shot(app, name):
    if SHOTS:
        Path(SHOTS).mkdir(parents=True, exist_ok=True)
        app.save_screenshot(f"{name}.svg", path=SHOTS)


async def test_navigation_and_all_sections_render(ctrl):
    app = SkarbonkaApp(ctrl, splash=False)
    async with app.run_test(size=SIZE) as pilot:
        await pilot.pause()
        shot(app, "1_pulpit")
        for n, name in enumerate(["transakcje", "budzety", "statystyki", "waluty",
                                  "ustawienia"], start=2):
            await pilot.press("down")
            await pilot.pause()
            shot(app, f"{n}_{name}")
        assert app.query_one("#content").current == "settings"
        await pilot.press("1")
        assert app.query_one("#content").current == "dashboard"


async def test_add_transaction_updates_only_affected_widgets(ctrl):
    app = SkarbonkaApp(ctrl, splash=False)
    async with app.run_test(size=SIZE) as pilot:
        await pilot.press("2")
        await pilot.pause()
        pane = app.query_one(TransactionsPane)
        table = pane.query_one(DataTable)
        before_rows = table.row_count
        bars_before = {b.id: b for b in app.query(BudgetBar)}

        await pilot.press("a")
        await pilot.pause()
        assert isinstance(app.screen, TransactionForm)
        form = app.screen
        form.query_one("#f-amount", Input).value = "12,34"
        form.query_one("#f-note", Input).value = "Kawa testowa"
        await pilot.pause()
        shot(app, "7_formularz")
        await pilot.press("enter")
        await pilot.pause()

        assert not isinstance(app.screen, TransactionForm)
        assert table.row_count == before_rows + 1
        # paski budżetów nie zostały przebudowane: to te same obiekty widgetów
        assert {b.id: b for b in app.query(BudgetBar)} == bars_before
        await pilot.press("ctrl+z")
        await pilot.pause()
        assert table.row_count == before_rows


async def test_form_shows_inline_errors(ctrl):
    app = SkarbonkaApp(ctrl, splash=False)
    async with app.run_test(size=SIZE) as pilot:
        await pilot.press("a")
        await pilot.pause()
        form = app.screen
        form.query_one("#f-amount", Input).value = "abc"
        await pilot.pause()
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(app.screen, TransactionForm)
        assert form.query_one("#e-amount").has_class("-visible")
        shot(app, "8_bledy_formularza")
        await pilot.press("escape")


async def test_period_navigation_updates_cards(ctrl):
    app = SkarbonkaApp(ctrl, splash=False)
    async with app.run_test(size=SIZE) as pilot:
        await pilot.pause()
        card = app.query_one("#card-income", StatCard)
        await pilot.press("left_square_bracket")
        await pilot.pause(0.8)
        assert ctrl.period().label == "Listopad 2026"
        assert card.value == ctrl.summary().income_cents


async def test_budget_edit_via_keyboard(ctrl):
    app = SkarbonkaApp(ctrl, splash=False)
    async with app.run_test(size=SIZE) as pilot:
        await pilot.press("3")
        await pilot.pause()
        focused = app.focused
        assert isinstance(focused, BudgetBar)
        await pilot.press("enter")
        await pilot.pause()
        app.screen.query_one("#f-limit", Input).value = "777"
        await pilot.press("enter")
        await pilot.pause()
        assert ctrl.budget_limit(focused.category_id) == 77700
        assert app.query_one(BudgetsPane).query_one(f"#budget-{focused.category_id}") is focused


async def test_splash_and_help(ctrl):
    app = SkarbonkaApp(ctrl, splash=True)
    async with app.run_test(size=SIZE) as pilot:
        await pilot.pause(0.6)
        shot(app, "0_splash")
        await pilot.press("space")
        await pilot.press("f1")
        await pilot.pause()
        shot(app, "9_pomoc")
        await pilot.press("escape")
