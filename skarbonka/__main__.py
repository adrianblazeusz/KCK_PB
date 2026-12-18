"""Punkt startowy: python -m skarbonka [--db PLIK] [--no-splash] [--empty]."""
from __future__ import annotations

import argparse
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


def main() -> None:
    parser = argparse.ArgumentParser(prog="skarbonka", description="Menedżer finansów w terminalu")
    parser.add_argument("--db", help="ścieżka do pliku bazy SQLite")
    parser.add_argument("--no-splash", action="store_true", help="pomiń ekran powitalny")
    parser.add_argument("--empty", action="store_true",
                        help="przy pierwszym uruchomieniu nie wczytuj danych demo")
    parser.add_argument("--ui", choices=["tui"], default="tui",
                        help="rodzaj interfejsu (w zadaniu 2 dojdzie 'gui')")
    args = parser.parse_args()

    ctrl = build_controller(args.db, demo=not args.empty)
    from .view.tui.app import SkarbonkaApp
    SkarbonkaApp(ctrl, splash=False if args.no_splash else None).run()
    ctrl.repo.close()


if __name__ == "__main__":
    main()
