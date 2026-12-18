"""Formularz dodawania/edycji transakcji z walidacją w locie i podglądem."""
from __future__ import annotations

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, RadioButton, RadioSet, Select

from ....controller import AppController, ValidationError
from ....controller.validation import DATE_FORMATS, check_amount, check_date
from ....model.entities import Interval, Kind
from ....model.money import parse_amount, format_money

FIELDS = ("kind", "amount", "currency", "date", "category_id", "account_id", "note", "repeat")


class TransactionForm(ModalScreen[int | None]):
    """Zwraca identyfikator zapisanej transakcji albo ``None`` (anulowano)."""

    BINDINGS = [
        Binding("escape", "cancel", "Anuluj"),
        Binding("ctrl+s", "save", "Zapisz", priority=True),
        Binding("ctrl+t", "toggle_kind", "Wydatek/Przychód", priority=True),
    ]

    def __init__(self, ctrl: AppController, tx_id: int | None = None,
                 kind: Kind = Kind.EXPENSE) -> None:
        super().__init__()
        self.ctrl = ctrl
        self.tx_id = tx_id
        self.initial = ctrl.transaction_form(tx_id) if tx_id else ctrl.default_form(kind)
        self.kind = Kind(self.initial["kind"])

    # ---------------------------------------------------------------- UI
    def compose(self) -> ComposeResult:
        v = self.initial
        title = "Edycja transakcji" if self.tx_id else "Nowa transakcja"
        fmt_hint = DATE_FORMATS.get(self.ctrl.settings.date_format, "")
        with Vertical(classes="dialog wide", id="tx-form"):
            yield Label(title, classes="dialog-title")
            with RadioSet(id="f-kind"):
                yield RadioButton("▼ Wydatek", value=self.kind is Kind.EXPENSE, id="k-expense")
                yield RadioButton("▲ Przychód", value=self.kind is Kind.INCOME, id="k-income")
            yield Label("", classes="field-error", id="e-kind")

            with Horizontal(classes="row"):
                with Vertical(classes="col"):
                    yield Label("Kwota", classes="field-label")
                    yield Input(v["amount"], placeholder="np. 24,99", id="f-amount")
                    yield Label("", classes="field-error", id="e-amount")
                with Vertical(classes="col narrow"):
                    yield Label("Waluta", classes="field-label")
                    yield Select([(c, c) for c in self.ctrl.currency_codes()],
                                 value=v["currency"], allow_blank=False, id="f-currency")
                    yield Label("", classes="field-error", id="e-currency")
                with Vertical(classes="col"):
                    yield Label("Data", classes="field-label")
                    yield Input(v["date"], placeholder=f"{fmt_hint}, wczoraj, -3", id="f-date")
                    yield Label("", classes="field-error", id="e-date")

            with Horizontal(classes="row"):
                with Vertical(classes="col"):
                    yield Label("Kategoria", classes="field-label")
                    yield Select(self._category_options(), value=v["category_id"] or Select.NULL,
                                 prompt="Wybierz kategorię", id="f-category_id")
                    yield Label("", classes="field-error", id="e-category_id")
                with Vertical(classes="col"):
                    yield Label("Konto", classes="field-label")
                    yield Select([(a.name, a.id) for a in self.ctrl.accounts()],
                                 value=v["account_id"], allow_blank=False, id="f-account_id")
                    yield Label("", classes="field-error", id="e-account_id")

            yield Label("Opis (opcjonalnie)", classes="field-label")
            yield Input(v["note"], placeholder="np. zakupy w Biedronce", id="f-note",
                        max_length=120)
            yield Label("", classes="field-error", id="e-note")

            if self.tx_id is None:
                yield Label("Powtarzaj", classes="field-label")
                yield Select([("Nie powtarzaj", "")] + [(i.label, i.value) for i in Interval],
                             value="", allow_blank=False, id="f-repeat")

            yield Label("", id="preview")
            with Horizontal(classes="dialog-buttons"):
                yield Button("Anuluj [Esc]", id="cancel")
                yield Button("Zapisz [Enter / Ctrl+S]", id="save", variant="primary")
            yield Label("Ctrl+T: przełącz wydatek/przychód · Tab: następne pole",
                        classes="field-hint")

    def on_mount(self) -> None:
        self.query_one("#f-amount", Input).focus()
        self._update_preview()

    def _category_options(self) -> list[tuple[str, int]]:
        return [(c.display, c.id) for c in self.ctrl.categories(self.kind)]

    # ---------------------------------------------------------- helpers
    def values(self) -> dict:
        out = {"kind": self.kind.value}
        for key in FIELDS[1:]:
            q = self.query(f"#f-{key}")
            if not q:
                continue
            w = q.first()
            val = w.value
            out[key] = None if val is Select.NULL else val
        return out

    def _show_error(self, key: str, msg: str | None) -> None:
        q = self.query(f"#e-{key}")
        if q:
            lbl = q.first(Label)
            lbl.update(f"✗ {msg}" if msg else "")
            lbl.set_class(bool(msg), "-visible")

    def _update_preview(self) -> None:
        v = self.values()
        try:
            cents = parse_amount(v.get("amount") or "")
            amount = format_money(self.kind.sign * cents, v.get("currency") or "PLN", True)
        except ValueError:
            amount = "?"
        cat = self.ctrl.category(v.get("category_id") or -1)
        acc = self.ctrl.account(v.get("account_id") or -1)
        style = "success" if self.kind is Kind.INCOME else "error"
        arrow = "▲" if self.kind is Kind.INCOME else "▼"
        parts = [f"[b ${style}]{arrow} {amount}[/]",
                 cat.display if cat else "brak kategorii",
                 acc.name if acc else "", v.get("note") or ""]
        self.query_one("#preview", Label).update(
            "Podgląd: " + "  ·  ".join(p for p in parts if p))

    # ------------------------------------------------------------ events
    @on(RadioSet.Changed, "#f-kind")
    def _kind_changed(self, event: RadioSet.Changed) -> None:
        self.kind = Kind.INCOME if event.pressed.id == "k-income" else Kind.EXPENSE
        select = self.query_one("#f-category_id", Select)
        options = self._category_options()
        select.set_options(options)
        last = self.ctrl.default_form(self.kind)["category_id"]
        if last is not None:
            select.value = last
        self._update_preview()

    @on(Input.Changed, "#f-amount")
    def _amount_changed(self, event: Input.Changed) -> None:
        self._show_error("amount", check_amount(event.value) if event.value else None)
        self._update_preview()

    @on(Input.Changed, "#f-date")
    def _date_changed(self, event: Input.Changed) -> None:
        self._show_error("date", check_date(event.value, self.ctrl.settings.date_format,
                                            self.ctrl.today()))

    @on(Select.Changed)
    @on(Input.Changed, "#f-note")
    def _other_changed(self) -> None:
        self._show_error("category_id", None)
        self._update_preview()

    @on(Input.Submitted)
    def _submitted(self) -> None:
        self.action_save()

    @on(Button.Pressed, "#save")
    def _save_pressed(self) -> None:
        self.action_save()

    @on(Button.Pressed, "#cancel")
    def _cancel_pressed(self) -> None:
        self.action_cancel()

    # ----------------------------------------------------------- actions
    def action_toggle_kind(self) -> None:
        target = "#k-income" if self.kind is Kind.EXPENSE else "#k-expense"
        self.query_one(target, RadioButton).value = True

    def action_cancel(self) -> None:
        self.dismiss(None)

    def action_save(self) -> None:
        for key in FIELDS:
            self._show_error(key, None)
        try:
            if self.tx_id is None:
                tx = self.ctrl.add_transaction(self.values())
            else:
                tx = self.ctrl.update_transaction(self.tx_id, self.values())
        except ValidationError as exc:
            for key, msg in exc.errors.items():
                self._show_error(key, msg)
            first = next(iter(exc.errors))
            if self.query(f"#f-{first}"):
                self.query_one(f"#f-{first}").focus()
            self.app.bell()
            return
        self.dismiss(tx.id)
