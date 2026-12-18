"""Punkt startowy: python -m skarbonka [--ui tui|gui] [--db PLIK] [--no-splash] [--empty].

Model i kontroler tworzone są RAZ. Widoki (tekstowy i graficzny) uruchamiane są
na zmianę w pętli z tym samym obiektem kontrolera: przełączenie trybu (F12) nie
traci danych ani stanu (wybrany miesiąc, otwarta sekcja, historia cofania).
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import sys
from pathlib import Path

from .controller import AppController
from .model.repository import Repository
from .model.settings import SettingsStore, data_dir


def build_controller(db: str | None = None, demo: bool = True) -> AppController:
    """Składa warstwę Model + Controller. Widok (TUI lub GUI) dostaje gotowy kontroler."""
    base = data_dir()
    repo = Repository(Path(db).expanduser() if db else base / "data.db")
    ctrl = AppController(repo, SettingsStore(base / "settings.json"))
    ctrl.bootstrap(demo=demo)
    return ctrl


def gui_available() -> bool:
    if importlib.util.find_spec("PySide6") is None:
        return False
    if sys.platform.startswith("linux"):
        return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
    return True


def tui_available() -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty()


def run(ctrl: AppController, mode: str, splash: bool = True) -> None:
    first = True
    while mode:
        if mode == "tui":
            from .view.tui.app import SkarbonkaApp
            result = SkarbonkaApp(ctrl, splash=None if first and splash else False,
                                  can_switch=gui_available()).run()
            mode = "gui" if result == "gui" else None
        else:
            from .view.gui.app import run_gui
            if tui_available():
                print("Skarbonka działa w oknie graficznym. "
                      "F12 w oknie wraca do trybu tekstowego.", flush=True)
            result = run_gui(ctrl, splash=first and splash, can_switch=tui_available())
            mode = "tui" if result == "tui" else None
        first = False


def main() -> None:
    parser = argparse.ArgumentParser(prog="skarbonka",
                                     description="Menedżer finansów: tryb tekstowy i graficzny")
    parser.add_argument("--ui", choices=["tui", "gui"], default="tui",
                        help="tryb startowy (domyślnie tekstowy); F12 przełącza w trakcie")
    parser.add_argument("--db", help="ścieżka do pliku bazy SQLite")
    parser.add_argument("--no-splash", action="store_true", help="pomiń ekran powitalny")
    parser.add_argument("--empty", action="store_true",
                        help="przy pierwszym uruchomieniu nie wczytuj danych demo")
    args = parser.parse_args()

    if args.ui == "gui" and not gui_available():
        parser.error("tryb graficzny wymaga PySide6 i środowiska graficznego")
    if args.ui == "tui" and not tui_available():
        parser.error("tryb tekstowy wymaga terminala (użyj --ui gui)")

    ctrl = build_controller(args.db, demo=not args.empty)
    try:
        run(ctrl, args.ui, splash=not args.no_splash)
    finally:
        ctrl.repo.close()


if __name__ == "__main__":
    main()
