"""Kontroler aplikacji: jedyny punkt wejścia dla widoków (TUI i w przyszłości GUI).

Widok wywołuje metody kontrolera (przypadki użycia), a o zmianach dowiaduje się
przez ``EventBus``. Kontroler nie wie nic o bibliotece interfejsu.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Callable

from ..model import importexport
from ..model.currency import CurrencyService
from ..model.demo import seed_defaults, seed_demo
from ..model.entities import (
    Account, Category, Interval, Kind, Period, Rate, RecurringRule, Settings,
    Transaction, TxFilter,
)
from ..model.events import (
    AccountsChanged, BudgetChanged, CategoriesChanged, DataReloaded, EventBus,
    PeriodChanged, RatesUpdated, RecurringChanged, SettingsChanged, TransactionAdded,
    TransactionDeleted, TransactionUpdated,
)
from ..model.money import amount_input_text, format_money, parse_amount
from ..model.repository import Repository
from ..model.services import (
    BudgetService, BudgetStatus, MonthPoint, RecurringService, StatsService, Summary,
    next_occurrence, period_for,
)
from ..model.settings import SettingsStore
from .validation import ValidationError, check_date, parse_date


@dataclass(frozen=True)
class TxRow:
    """Dane transakcji przygotowane do wyświetlenia (DTO)."""
    id: int
    date: date
    date_text: str
    kind: Kind
    amount_text: str
    signed_base_cents: int
    category_id: int
    category_text: str
    account_id: int
    account_text: str
    note: str
    recurring: bool


@dataclass(frozen=True)
class RecurringRow:
    id: int
    text: str
    amount_text: str
    interval_text: str
    next_text: str
    kind: Kind


class AppController:
    UNDO_LIMIT = 50

    def __init__(self, repo: Repository, settings_store: SettingsStore | None = None,
                 bus: EventBus | None = None, currency: CurrencyService | None = None,
                 today: Callable[[], date] = date.today) -> None:
        self.repo = repo
        self.bus = bus or EventBus()
        self.settings_store = settings_store or SettingsStore(None)
        self.settings: Settings = self.settings_store.load()
        self.currency = currency or CurrencyService(repo)
        self.stats = StatsService(repo)
        self.budgets = BudgetService(repo)
        self.recurring_service = RecurringService(repo)
        self.today = today
        self.period_offset = 0
        # Stan interfejsu niezależny od biblioteki (np. otwarta sekcja). Dzięki temu
        # po przełączeniu trybu tekstowy <-> graficzny użytkownik wraca w to samo miejsce.
        self.ui_state: dict[str, object] = {}
        self._undo: list[tuple[str, Callable[[], None]]] = []
        self._cat_cache: dict[int, Category] | None = None
        self._acc_cache: dict[int, Account] | None = None

    # ============================================================ start-up
    def bootstrap(self, demo: bool = True) -> int:
        """Przygotowuje bazę przy pierwszym uruchomieniu i księguje transakcje cykliczne."""
        if self.repo.is_empty():
            if demo:
                seed_demo(self.repo, self.today())
            else:
                seed_defaults(self.repo)
        self._invalidate()
        return self.apply_recurring()

    def _invalidate(self) -> None:
        self._cat_cache = None
        self._acc_cache = None

    # ============================================================== lookup
    def _cats(self) -> dict[int, Category]:
        if self._cat_cache is None:
            self._cat_cache = {c.id: c for c in self.repo.categories()}
        return self._cat_cache

    def _accs(self) -> dict[int, Account]:
        if self._acc_cache is None:
            self._acc_cache = {a.id: a for a in self.repo.accounts()}
        return self._acc_cache

    def categories(self, kind: Kind | None = None) -> list[Category]:
        return [c for c in self._cats().values() if kind is None or c.kind is kind]

    def category(self, cat_id: int) -> Category | None:
        return self._cats().get(cat_id)

    def accounts(self) -> list[Account]:
        return list(self._accs().values())

    def account(self, acc_id: int) -> Account | None:
        return self._accs().get(acc_id)

    def get_transaction(self, tx_id: int) -> Transaction | None:
        return self.repo.get_transaction(tx_id)

    # ============================================================== period
    def period(self, offset: int | None = None) -> Period:
        off = self.period_offset if offset is None else offset
        return period_for(self.today(), self.settings.month_start_day, off)

    def shift_period(self, delta: int) -> Period:
        self.period_offset += delta
        self.bus.publish(PeriodChanged())
        return self.period()

    def reset_period(self) -> Period:
        self.period_offset = 0
        self.bus.publish(PeriodChanged())
        return self.period()

    # ========================================================= formatting
    def fmt_date(self, d: date) -> str:
        return d.strftime(self.settings.date_format)

    def fmt_money(self, cents: int, currency: str = "PLN", signed: bool = False) -> str:
        return format_money(cents, currency, signed)

    def row(self, tx: Transaction) -> TxRow:
        cat = self.category(tx.category_id)
        acc = self.account(tx.account_id)
        amount = format_money(tx.kind.sign * tx.amount_cents, tx.currency, signed=True)
        if tx.currency != "PLN":
            amount += f" ({format_money(tx.signed_base_cents)})"
        return TxRow(
            id=tx.id, date=tx.date, date_text=self.fmt_date(tx.date), kind=tx.kind,
            amount_text=amount, signed_base_cents=tx.signed_base_cents,
            category_id=tx.category_id, category_text=cat.display if cat else "?",
            account_id=tx.account_id, account_text=acc.name if acc else "?",
            note=tx.note, recurring=tx.recurring_id is not None)

    # ============================================================ queries
    def list_transactions(self, flt: TxFilter | None = None) -> list[TxRow]:
        flt = flt or TxFilter()
        txs = self.repo.transactions(flt.date_from, flt.date_to)
        return [self.row(t) for t in txs if self.matches(t, flt)]

    def matches(self, tx: Transaction, flt: TxFilter) -> bool:
        cat = self.category(tx.category_id)
        return flt.matches(tx, cat.name if cat else "")

    def recent(self, n: int = 8) -> list[TxRow]:
        return [self.row(t) for t in self.repo.transactions()[:n]]

    def summary(self) -> Summary:
        return self.stats.summary(self.period())

    def budget_status(self, category_id: int | None = None) -> list[BudgetStatus]:
        return self.budgets.status(self.period(), category_id)

    def budget_level(self, status: BudgetStatus) -> str:
        """'ok' / 'warn' / 'over': poziom wykorzystania budżetu."""
        if status.ratio > 1:
            return "over"
        if status.ratio * 100 >= self.settings.budget_warn_pct:
            return "warn"
        return "ok"

    def budget_warning(self, category_id: int) -> tuple[str, str] | None:
        """Komunikat po zapisaniu wydatku: (poziom 'warn'/'over', treść) albo None."""
        for st in self.budget_status(category_id):
            level = self.budget_level(st)
            if level == "over":
                return level, (f"{st.category.display}: przekroczono budżet "
                               f"({st.ratio * 100:.0f}%)")
            if level == "warn":
                return level, (f"{st.category.display}: wykorzystano "
                               f"{st.ratio * 100:.0f}% budżetu")
        return None

    def budget_alerts(self) -> list[BudgetStatus]:
        return [s for s in self.budget_status() if self.budget_level(s) != "ok"]

    def budget_limit(self, category_id: int) -> int | None:
        for b in self.repo.budgets():
            if b.category_id == category_id:
                return b.limit_cents
        return None

    def trend(self, months: int = 6) -> list[MonthPoint]:
        ref = self.period().end
        return self.stats.trend(ref, self.settings.month_start_day, months)

    def by_category(self, kind: Kind = Kind.EXPENSE) -> list[tuple[Category, int]]:
        data = self.stats.by_category(self.period(), kind)
        return [(self.category(cid), v) for cid, v in data.items() if self.category(cid)]

    def daily_expenses(self) -> list[int]:
        return self.stats.daily_expenses(self.period())

    def top_expenses(self, n: int = 5) -> list[TxRow]:
        return [self.row(t) for t in self.stats.top_expenses(self.period(), n)]

    def account_balances(self) -> list[tuple[Account, int]]:
        bal = self.stats.account_balances()
        return [(a, bal.get(a.id, 0)) for a in self.accounts()]

    def total_balance(self) -> int:
        return sum(v for _, v in self.account_balances())

    # =========================================================== currency
    def rates(self) -> list[Rate]:
        return self.currency.rates()

    def currency_codes(self) -> list[str]:
        return self.currency.codes()

    def rates_are_fallback(self) -> bool:
        return self.currency.is_fallback()

    def download_rates(self) -> list[Rate]:
        """Operacja sieciowa: można wołać z wątku roboczego (brak skutków ubocznych)."""
        return self.currency.download()

    def apply_rates(self, rates: list[Rate]) -> None:
        self.currency.store(rates)
        self.bus.publish(RatesUpdated(online=True))

    def convert(self, amount_text: str, src: str, dst: str) -> int:
        cents = parse_amount(amount_text)
        result = self.currency.convert(cents, src, dst)
        if result is None:
            raise ValueError("Brak kursu dla wybranej waluty")
        return result

    # ======================================================= transactions
    def build_transaction(self, form: dict, tx_id: int | None = None) -> Transaction:
        """Waliduje słownik pól formularza i tworzy obiekt transakcji.

        Klucze: kind, amount, currency, date, category_id, account_id, note.
        Rzuca ``ValidationError`` z błędami przypisanymi do pól.
        """
        errors: dict[str, str] = {}
        try:
            kind = Kind(form.get("kind") or Kind.EXPENSE)
        except ValueError:
            errors["kind"] = "Wybierz typ"
            kind = Kind.EXPENSE
        cents = 0
        try:
            cents = parse_amount(str(form.get("amount", "")))
        except ValueError as exc:
            errors["amount"] = str(exc)
        currency = form.get("currency") or "PLN"
        rate = self.currency.rate(currency)
        if rate is None:
            errors["currency"] = "Brak kursu, odśwież kursy w zakładce Waluty"
        d = self.today()
        date_err = check_date(str(form.get("date", "")), self.settings.date_format, self.today())
        if date_err:
            errors["date"] = date_err
        else:
            d = parse_date(str(form.get("date", "")), self.settings.date_format, self.today())
        cat = self.category(form.get("category_id") or -1)
        if cat is None:
            errors["category_id"] = "Wybierz kategorię"
        elif cat.kind is not kind:
            errors["category_id"] = f"Kategoria nie pasuje do typu: {kind.label.lower()}"
        if self.account(form.get("account_id") or -1) is None:
            errors["account_id"] = "Wybierz konto"
        note = str(form.get("note", "")).strip()
        if len(note) > 120:
            errors["note"] = "Opis może mieć maks. 120 znaków"
        if errors:
            raise ValidationError(errors)
        return Transaction(tx_id, kind, cents, currency, rate or 1.0, d,
                           form["category_id"], form["account_id"], note,
                           form.get("recurring_id"))

    def add_transaction(self, form: dict) -> Transaction:
        tx = self.build_transaction(form)
        repeat = form.get("repeat")
        if repeat:
            rule = self.repo.add_recurring(RecurringRule(
                None, tx.kind, tx.amount_cents, tx.currency, tx.category_id, tx.account_id,
                tx.note, Interval(repeat), next_occurrence(tx.date, Interval(repeat))))
            tx = tx.copy(recurring_id=rule.id)
            self.bus.publish(RecurringChanged())
        tx = self.repo.add_transaction(tx)
        self._push_undo(f"dodanie: {tx.note or self.category(tx.category_id).name}",
                        lambda t=tx: self._delete(t.id, record=False))
        self.bus.publish(TransactionAdded(tx))
        return tx

    def update_transaction(self, tx_id: int, form: dict) -> Transaction:
        old = self.repo.get_transaction(tx_id)
        if old is None:
            raise ValidationError({"_": "Transakcja nie istnieje"})
        form = {**form, "recurring_id": old.recurring_id}
        new = self.build_transaction(form, tx_id)
        self.repo.update_transaction(new)
        self._push_undo("edycję transakcji", lambda: self._restore(old))
        self.bus.publish(TransactionUpdated(old, new))
        return new

    def _restore(self, old: Transaction) -> None:
        current = self.repo.get_transaction(old.id)
        self.repo.update_transaction(old)
        if current:
            self.bus.publish(TransactionUpdated(current, old))

    def delete_transaction(self, tx_id: int) -> Transaction | None:
        return self._delete(tx_id, record=True)

    def _delete(self, tx_id: int, record: bool) -> Transaction | None:
        tx = self.repo.get_transaction(tx_id)
        if tx is None:
            return None
        self.repo.delete_transaction(tx_id)
        if record:
            self._push_undo("usunięcie transakcji", lambda t=tx: self._readd(t))
        self.bus.publish(TransactionDeleted(tx))
        return tx

    def _readd(self, tx: Transaction) -> None:
        tx = self.repo.add_transaction(tx)  # zachowuje identyfikator
        self.bus.publish(TransactionAdded(tx))

    def transaction_form(self, tx_id: int) -> dict:
        """Wartości startowe formularza edycji."""
        tx = self.repo.get_transaction(tx_id)
        return {"kind": tx.kind.value, "amount": amount_input_text(tx.amount_cents),
                "currency": tx.currency, "date": self.fmt_date(tx.date),
                "category_id": tx.category_id, "account_id": tx.account_id, "note": tx.note}

    def default_form(self, kind: Kind = Kind.EXPENSE) -> dict:
        last = next((t for t in self.repo.transactions() if t.kind is kind), None)
        cats = self.categories(kind)
        return {"kind": kind.value, "amount": "", "currency": self.settings.default_currency,
                "date": self.fmt_date(self.today()),
                "category_id": last.category_id if last else (cats[0].id if cats else None),
                "account_id": last.account_id if last else self.accounts()[0].id,
                "note": ""}

    # ================================================================ undo
    def _push_undo(self, label: str, action: Callable[[], None]) -> None:
        self._undo.append((label, action))
        del self._undo[:-self.UNDO_LIMIT]

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    def undo(self) -> str | None:
        if not self._undo:
            return None
        label, action = self._undo.pop()
        action()
        return label

    # ============================================================ budgets
    def set_budget(self, category_id: int, limit_text: str) -> int | None:
        text = limit_text.strip()
        new = None if text in ("", "0") else parse_amount(text)
        old = self.budget_limit(category_id)
        self.repo.set_budget(category_id, new)
        self._push_undo("zmianę budżetu", lambda: self._set_budget_raw(category_id, old))
        self.bus.publish(BudgetChanged(category_id))
        return new

    def _set_budget_raw(self, category_id: int, value: int | None) -> None:
        self.repo.set_budget(category_id, value)
        self.bus.publish(BudgetChanged(category_id))

    # ================================================ categories, accounts
    def add_category(self, name: str, icon: str, kind: Kind) -> Category:
        name = name.strip()
        if not name:
            raise ValidationError({"name": "Podaj nazwę"})
        if any(c.name.lower() == name.lower() and c.kind is kind for c in self.categories()):
            raise ValidationError({"name": "Taka kategoria już istnieje"})
        cat = self.repo.add_category(Category(None, name, icon.strip() or "•", kind))
        self._invalidate()
        self.bus.publish(CategoriesChanged())
        return cat

    def delete_category(self, cat_id: int) -> None:
        if self.repo.category_in_use(cat_id):
            raise ValidationError({"_": "Kategoria ma transakcje, nie można jej usunąć"})
        self.repo.delete_category(cat_id)
        self._invalidate()
        self.bus.publish(CategoriesChanged())

    def add_account(self, name: str, initial_text: str = "") -> Account:
        name = name.strip()
        errors = {}
        if not name:
            errors["name"] = "Podaj nazwę"
        elif any(a.name.lower() == name.lower() for a in self.accounts()):
            errors["name"] = "Takie konto już istnieje"
        initial = 0
        if initial_text.strip():
            try:
                initial = parse_amount(initial_text)
            except ValueError as exc:
                errors["initial"] = str(exc)
        if errors:
            raise ValidationError(errors)
        acc = self.repo.add_account(Account(None, name, initial))
        self._invalidate()
        self.bus.publish(AccountsChanged())
        return acc

    def delete_account(self, acc_id: int) -> None:
        if self.repo.account_in_use(acc_id):
            raise ValidationError({"_": "Konto ma transakcje, nie można go usunąć"})
        if len(self.accounts()) <= 1:
            raise ValidationError({"_": "Musi zostać co najmniej jedno konto"})
        self.repo.delete_account(acc_id)
        self._invalidate()
        self.bus.publish(AccountsChanged())

    # ========================================================== recurring
    def recurring_rows(self) -> list[RecurringRow]:
        rows = []
        for r in self.repo.recurring():
            cat = self.category(r.category_id)
            rows.append(RecurringRow(
                r.id, f"{cat.display if cat else '?'}  {r.note}",
                format_money(r.kind.sign * r.amount_cents, r.currency, signed=True),
                r.interval.label, self.fmt_date(r.next_date), r.kind))
        return rows

    def delete_recurring(self, rule_id: int) -> None:
        self.repo.delete_recurring(rule_id)
        self.bus.publish(RecurringChanged())

    def apply_recurring(self) -> int:
        due = self.recurring_service.due_transactions(self.today())
        for rule, tx in due:
            rate = self.currency.rate(tx.currency) or 1.0
            added = self.repo.add_transaction(tx.copy(rate=rate))
            self.repo.update_recurring(rule)
            self.bus.publish(TransactionAdded(added))
        if due:
            self.bus.publish(RecurringChanged())
        return len(due)

    # =========================================================== settings
    def update_settings(self, **changes) -> None:
        if "month_start_day" in changes:
            changes["month_start_day"] = max(1, min(28, int(changes["month_start_day"])))
        if "budget_warn_pct" in changes:
            changes["budget_warn_pct"] = max(1, min(100, int(changes["budget_warn_pct"])))
        changed = tuple(k for k, v in changes.items() if getattr(self.settings, k) != v)
        if not changed:
            return
        for k in changed:
            setattr(self.settings, k, changes[k])
        self.settings_store.save(self.settings)
        self.bus.publish(SettingsChanged(changed))

    def settings_dict(self) -> dict:
        return asdict(self.settings)

    # ===================================================== import, export
    def export_path(self, fmt: str) -> Path:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return Path(self.settings.export_dir).expanduser() / f"skarbonka_{stamp}.{fmt}"

    def export_data(self, fmt: str, path: Path | None = None) -> tuple[Path, int]:
        path = path or self.export_path(fmt)
        fn = importexport.export_csv if fmt == "csv" else importexport.export_json
        return path, fn(self.repo, path)

    def import_data(self, path_text: str) -> int:
        path = Path(path_text.strip()).expanduser()
        if not path.is_file():
            raise ValidationError({"path": "Plik nie istnieje"})
        try:
            if path.suffix.lower() == ".json":
                n = importexport.import_json(self.repo, path)
            elif path.suffix.lower() == ".csv":
                n = importexport.import_csv(self.repo, path)
            else:
                raise ValidationError({"path": "Obsługiwane formaty: .csv, .json"})
        except (ValueError, KeyError) as exc:
            raise ValidationError({"path": f"Nie udało się wczytać: {exc}"}) from exc
        self._reload()
        return n

    def reset_data(self, demo: bool) -> None:
        self.repo.wipe()
        if demo:
            seed_demo(self.repo, self.today())
        else:
            seed_defaults(self.repo)
        self._reload()

    def _reload(self) -> None:
        self._invalidate()
        self._undo.clear()
        self.bus.publish(DataReloaded())
