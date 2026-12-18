"""Model i kontroler nie mogą zależeć od biblioteki interfejsu (warunek przenośności do GUI)."""
import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "skarbonka"
FORBIDDEN = ("textual", "rich", "tkinter", "PySide6", "PyQt5", "PyQt6")


@pytest.mark.parametrize("layer", ["model", "controller"])
def test_layer_has_no_ui_imports(layer):
    for file in (ROOT / layer).rglob("*.py"):
        tree = ast.parse(file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names = [node.module]
            for name in names:
                assert name.split(".")[0] not in FORBIDDEN, f"{file.name} importuje {name}"
