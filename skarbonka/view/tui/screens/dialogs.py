"""Okna dialogowe: potwierdzenie oraz uniwersalny formularz kilku pól."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Select

from ....controller import ValidationError


class ConfirmScreen(ModalScreen[bool]):
    """Pytanie Tak/Nie. Domyślnie zaznaczona bezpieczna opcja (Anuluj)."""

    BINDINGS = [Binding("escape,n", "answer(False)", "Anuluj"),
                Binding("y,t", "answer(True)", "Tak")]

    def __init__(self, title: str, message: str, yes: str = "Tak", danger: bool = True) -> None:
        super().__init__()
        self.title_text, self.message, self.yes, self.danger = title, message, yes, danger

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label(self.title_text, classes="dialog-title")
            yield Label(self.message, classes="dialog-body")
            with Horizontal(classes="dialog-buttons"):
                yield Button("Anuluj [n]", id="no")
                yield Button(f"{self.yes} [t]", id="yes",
                             variant="error" if self.danger else "primary")

    def on_mount(self) -> None:
        self.query_one("#no", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "yes")

    def action_answer(self, value: bool) -> None:
        self.dismiss(value)


@dataclass
class FieldSpec:
    key: str
    label: str
    value: Any = ""
    placeholder: str = ""
    options: list[tuple[str, Any]] | None = None   # gdy podane: pole wyboru
    hint: str = ""


@dataclass
class FormSpec:
    title: str
    fields: list[FieldSpec]
    submit_label: str = "Zapisz"
    description: str = ""
    extra: dict = field(default_factory=dict)


class FieldsScreen(ModalScreen[Any]):
    """Prosty formularz. ``on_submit(values)`` zapisuje dane lub rzuca ValidationError.

    Błędy wyświetlane są bezpośrednio pod polami, a okno zamyka się dopiero
    po poprawnym zapisie.
    """

    BINDINGS = [Binding("escape", "cancel", "Anuluj"),
                Binding("ctrl+s", "submit", "Zapisz", priority=True)]

    def __init__(self, spec: FormSpec, on_submit: Callable[[dict], Any]) -> None:
        super().__init__()
        self.spec = spec
        self.on_submit = on_submit

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label(self.spec.title, classes="dialog-title")
            if self.spec.description:
                yield Label(self.spec.description, classes="dialog-body")
            for f in self.spec.fields:
                yield Label(f.label, classes="field-label")
                if f.options is not None:
                    yield Select(f.options, value=f.value, allow_blank=False, id=f"f-{f.key}")
                else:
                    yield Input(str(f.value), placeholder=f.placeholder, id=f"f-{f.key}")
                if f.hint:
                    yield Label(f.hint, classes="field-hint")
                yield Label("", classes="field-error", id=f"e-{f.key}")
            yield Label("", classes="field-error", id="e-_")
            with Horizontal(classes="dialog-buttons"):
                yield Button("Anuluj [Esc]", id="cancel")
                yield Button(f"{self.spec.submit_label} [Ctrl+S]", id="ok", variant="primary")

    def values(self) -> dict:
        out = {}
        for f in self.spec.fields:
            w = self.query_one(f"#f-{f.key}")
            out[f.key] = w.value
        return out

    def action_submit(self) -> None:
        for lbl in self.query(".field-error").results(Label):
            lbl.update("")
            lbl.remove_class("-visible")
        try:
            result = self.on_submit(self.values())
        except ValidationError as exc:
            first = None
            for key, msg in exc.errors.items():
                matches = self.query(f"#e-{key}")
                lbl = matches.first(Label) if matches else self.query_one("#e-_", Label)
                lbl.update(f"✗ {msg}")
                lbl.add_class("-visible")
                if first is None and self.query(f"#f-{key}"):
                    first = self.query_one(f"#f-{key}")
            if first is not None:
                first.focus()
            self.app.bell()
            return
        self.dismiss(result if result is not None else True)

    def action_cancel(self) -> None:
        self.dismiss(None)

    @on(Input.Submitted)
    def _enter(self) -> None:
        self.action_submit()

    @on(Button.Pressed, "#ok")
    def _ok(self) -> None:
        self.action_submit()

    @on(Button.Pressed, "#cancel")
    def _cancel(self) -> None:
        self.dismiss(None)
