"""Testy widoku graficznego (PySide6, platforma offscreen) i przełączania trybów."""
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from skarbonka.model.entities import Kind  # noqa: E402
from skarbonka.view.common import UI_SECTION  # noqa: E402
from skarbonka.view.gui.app import MainWindow, ensure_app  # noqa: E402
from skarbonka.view.gui.dialogs import TransactionDialog  # noqa: E402
from skarbonka.view.gui.widgets import BudgetRow  # noqa: E402

SHOTS = os.environ.get("SKARBONKA_SHOTS")


def shot(widget, name):
    if SHOTS:
        Path(SHOTS).mkdir(parents=True, exist_ok=True)
        QApplication.processEvents()
        widget.grab().save(str(Path(SHOTS) / f"gui_{name}.png"))


@pytest.fixture
def window(ctrl):
    ensure_app()
    w = MainWindow(ctrl)
    w.resize(1400, 900)
    w.show()
    QApplication.processEvents()
    yield w
    w.close()
    QApplication.processEvents()


def form(ctrl, **over):
    f = ctrl.default_form(Kind.EXPENSE)
    f.update(amount="25,50", note="Test GUI")
    f.update(over)
    return f


def test_all_pages_render(window):
    for n, key in enumerate(["dashboard", "transactions", "budgets", "stats", "currency",
                             "settings"], start=1):
        window.goto(key)
        QApplication.processEvents()
        assert window.current_page() is window.pages[key]
        shot(window, f"{n}_{key}")


def test_add_and_undo_update_only_affected_widgets(window, ctrl):
    page = window.pages["transactions"]
    rows_before = page.model.rowCount()
    budget_rows = dict(window.pages["budgets"].rows)
    tx = ctrl.add_transaction(form(ctrl))
    assert page.model.rowCount() == rows_before + 1
    assert page.model.rows[-1].id == tx.id
    # wiersze budżetów nie zostały przebudowane: te same obiekty widgetów
    assert window.pages["budgets"].rows == budget_rows
    assert all(isinstance(r, BudgetRow) for r in budget_rows.values())
    window.undo()
    assert page.model.rowCount() == rows_before


def test_edit_changes_only_modified_cells(window, ctrl):
    tx = ctrl.add_transaction(form(ctrl))
    model = window.pages["transactions"].model
    changed = []
    model.dataChanged.connect(lambda a, b: changed.append(a.column()))
    ctrl.update_transaction(tx.id, form(ctrl, note="Inny opis"))
    assert changed == [2]  # tylko kolumna "Opis"


def test_dialog_validation_and_save(window, ctrl):
    dlg = TransactionDialog(ctrl, parent=window)
    dlg.amount.setText("abc")
    dlg.save()
    assert dlg.saved_id is None
    assert dlg.errors["amount"].isVisibleTo(dlg)
    shot(dlg, "7_formularz_blad")
    dlg.amount.setText("12,50")
    dlg.note.setText("Kawa")
    dlg.save()
    assert dlg.saved_id is not None
    assert ctrl.get_transaction(dlg.saved_id).amount_cents == 1250


def test_period_and_theme(window, ctrl):
    ctrl.shift_period(-1)
    assert window.period_lbl.text() == "Listopad 2026"
    ctrl.update_settings(theme="textual-light")
    assert window.pal.dark is False
    shot(window, "8_jasny_motyw")


async def test_switch_tui_to_gui_and_back_keeps_state(ctrl):
    """F12 w TUI kończy widok tekstowy z wynikiem 'gui'; okno Qt startuje w tym samym
    miejscu (sekcja, miesiąc), a F12 w oknie prosi o powrót do TUI."""
    from skarbonka.view.tui.app import SkarbonkaApp

    tui = SkarbonkaApp(ctrl, splash=False)
    async with tui.run_test(size=(130, 40)) as pilot:
        await pilot.press("3")              # Budżety
        await pilot.press("left_square_bracket")  # poprzedni miesiąc
        await pilot.press("a")
        await pilot.pause()
        tui.screen.query_one("#f-amount").value = "9,99"
        await pilot.press("enter")          # dodaj wydatek w TUI
        await pilot.pause()
        await pilot.press("f12")
    assert tui.return_value == "gui"
    assert ctrl.ui_state[UI_SECTION] == "budgets"
    undo_depth = len(ctrl._undo)

    ensure_app()
    gui = MainWindow(ctrl)
    try:
        assert gui.current_page() is gui.pages["budgets"]
        assert gui.period_lbl.text() == "Listopad 2026"
        assert gui.undo_btn.isEnabled() and len(ctrl._undo) == undo_depth
        gui.undo()                          # cofa operację wykonaną w trybie tekstowym
        assert len(ctrl._undo) == undo_depth - 1
        gui.switch_mode()
        assert gui.next_mode == "tui"
    finally:
        gui.close()
