from datetime import date

import pytest

from skarbonka.controller import ValidationError
from skarbonka.model.entities import Kind
from skarbonka.model.events import (
    BudgetChanged, DataReloaded, TransactionAdded, TransactionDeleted, TransactionUpdated,
)


def form(ctrl, **over):
    f = ctrl.default_form(Kind.EXPENSE)
    f.update(amount="25,50", note="Test")
    f.update(over)
    return f


def test_add_publishes_event_with_tx(ctrl, events):
    before = ctrl.summary().expense_cents
    tx = ctrl.add_transaction(form(ctrl))
    assert isinstance(events[-1], TransactionAdded) and events[-1].tx.id == tx.id
    assert ctrl.summary().expense_cents == before + 2550


def test_validation_reports_fields(ctrl):
    with pytest.raises(ValidationError) as exc:
        ctrl.add_transaction(form(ctrl, amount="abc", date="31.02.2026", category_id=None))
    assert set(exc.value.errors) == {"amount", "date", "category_id"}


def test_category_kind_mismatch(ctrl):
    income_cat = ctrl.categories(Kind.INCOME)[0]
    with pytest.raises(ValidationError) as exc:
        ctrl.add_transaction(form(ctrl, category_id=income_cat.id))
    assert "category_id" in exc.value.errors


def test_date_shortcuts(ctrl):
    tx = ctrl.add_transaction(form(ctrl, date="wczoraj"))
    assert tx.date == date(2026, 12, 17)


def test_update_and_undo(ctrl, events):
    tx = ctrl.add_transaction(form(ctrl))
    ctrl.update_transaction(tx.id, form(ctrl, amount="99"))
    assert isinstance(events[-1], TransactionUpdated)
    assert ctrl.get_transaction(tx.id).amount_cents == 9900
    ctrl.undo()
    assert ctrl.get_transaction(tx.id).amount_cents == 2550


def test_delete_and_undo_restores_same_id(ctrl, events):
    tx = ctrl.add_transaction(form(ctrl))
    ctrl.delete_transaction(tx.id)
    assert isinstance(events[-1], TransactionDeleted)
    assert ctrl.get_transaction(tx.id) is None
    assert ctrl.undo() == "usunięcie transakcji"
    assert ctrl.get_transaction(tx.id) is not None
    assert isinstance(events[-1], TransactionAdded)


def test_budget_level_and_event(ctrl, events):
    cat = next(c for c in ctrl.categories(Kind.EXPENSE) if c.name == "Edukacja")
    ctrl.set_budget(cat.id, "10")
    assert isinstance(events[-1], BudgetChanged) and events[-1].category_id == cat.id
    ctrl.add_transaction(form(ctrl, category_id=cat.id, amount="20"))
    status = ctrl.budget_status(cat.id)[0]
    assert ctrl.budget_level(status) == "over"


def test_repeat_creates_rule(ctrl):
    n = len(ctrl.recurring_rows())
    ctrl.add_transaction(form(ctrl, repeat="monthly"))
    assert len(ctrl.recurring_rows()) == n + 1


def test_export_import_roundtrip(ctrl, tmp_path, events):
    path, n = ctrl.export_data("json", tmp_path / "b.json")
    total = ctrl.total_balance()
    ctrl.reset_data(demo=False)
    assert ctrl.list_transactions() == []
    assert ctrl.import_data(str(path)) == n
    assert ctrl.total_balance() == total
    assert isinstance(events[-1], DataReloaded)


def test_csv_import_appends(ctrl, tmp_path):
    path, n = ctrl.export_data("csv", tmp_path / "t.csv")
    ctrl.import_data(str(path))
    assert len(ctrl.list_transactions()) == 2 * n


def test_settings_persist(ctrl, tmp_path):
    from skarbonka.model.settings import SettingsStore
    ctrl.settings_store = SettingsStore(tmp_path / "s.json")
    ctrl.update_settings(month_start_day=40, theme="nord")
    assert ctrl.settings.month_start_day == 28
    assert SettingsStore(tmp_path / "s.json").load().theme == "nord"


def test_period_shift(ctrl):
    assert ctrl.period().label == "Grudzień 2026"
    ctrl.shift_period(-1)
    assert ctrl.period().label == "Listopad 2026"
