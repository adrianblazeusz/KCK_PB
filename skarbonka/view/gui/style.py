"""Palety kolorów i arkusz stylów Qt (QSS) dla widoku graficznego.

Motyw jest wspólnym ustawieniem obu trybów (``settings.theme``), więc zmiana motywu
w trybie tekstowym jest widoczna także w graficznym i odwrotnie.
"""
from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Palette:
    bg: str
    surface: str
    panel: str
    border: str
    text: str
    muted: str
    primary: str
    on_primary: str
    accent: str
    success: str
    warning: str
    error: str
    dark: bool = True


DARK = Palette(bg="#13151D", surface="#1B1E29", panel="#262A3A", border="#343A50",
               text="#E8E6E3", muted="#9AA0B4", primary="#F9A826", on_primary="#13151D",
               accent="#4DD0E1", success="#5FD068", warning="#FFB020", error="#FF5C70")
LIGHT = Palette(bg="#F3F4F8", surface="#FFFFFF", panel="#E9ECF3", border="#D3D7E2",
                text="#1E2230", muted="#646B80", primary="#E08A00", on_primary="#FFFFFF",
                accent="#00838F", success="#23964A", warning="#B86E00", error="#D3304A",
                dark=False)
CONTRAST = Palette(bg="#000000", surface="#000000", panel="#1C1C1C", border="#FFFFFF",
                   text="#FFFFFF", muted="#E0E0E0", primary="#FFFF00", on_primary="#000000",
                   accent="#00FFFF", success="#00FF00", warning="#FFAA00", error="#FF5050")

# Akcent dla motywów o nazwach zgodnych z trybem tekstowym.
ACCENTS = {"nord": "#88C0D0", "gruvbox": "#FE8019", "dracula": "#BD93F9",
           "tokyo-night": "#7AA2F7", "catppuccin-mocha": "#CBA6F7", "monokai": "#A6E22E",
           "textual-dark": "#0178D4", "textual-light": "#0178D4", "solarized-light": "#268BD2"}
LIGHT_THEMES = {"textual-light", "solarized-light"}


def palette_for(theme: str) -> Palette:
    if theme == "skarbonka-kontrast":
        return CONTRAST
    base = LIGHT if theme in LIGHT_THEMES else DARK
    if theme in ACCENTS:
        base = replace(base, primary=ACCENTS[theme],
                       on_primary="#FFFFFF" if not base.dark else "#13151D")
    return base


def stylesheet(p: Palette, font_px: int = 14) -> str:
    focus_w = "3px" if p is CONTRAST else "2px"
    return f"""
* {{ font-size: {font_px}px; }}
QMainWindow, QDialog, QWidget#page, QScrollArea, QScrollArea > QWidget > QWidget {{
    background: {p.bg}; color: {p.text};
}}
QWidget {{ color: {p.text}; }}
QToolTip {{ background: {p.panel}; color: {p.text}; border: 1px solid {p.border}; padding: 4px; }}

/* ---------------------------------------------------------------- pasek boczny */
QFrame#sidebar {{ background: {p.surface}; border-right: 1px solid {p.border}; }}
QLabel#logo {{ font-size: 22px; font-weight: 800; color: {p.primary}; padding: 6px 4px 14px 4px; }}
QListWidget#nav {{ background: transparent; border: none; outline: none; }}
QListWidget#nav::item {{ padding: 10px 12px; border-radius: 8px; margin: 2px 0; color: {p.text}; }}
QListWidget#nav::item:hover {{ background: {p.panel}; }}
QListWidget#nav::item:selected {{ background: {p.primary}; color: {p.on_primary}; font-weight: 700; }}
QLabel#periodLabel {{ font-weight: 700; color: {p.primary}; font-size: 15px; }}
QLabel#hint, QLabel[cls="hint"] {{ color: {p.muted}; font-size: 12px; }}

/* ------------------------------------------------------------------- nagłówek */
QLabel#pageTitle {{ font-size: 24px; font-weight: 800; }}
QLabel#pageSubtitle {{ color: {p.muted}; font-size: 13px; }}

/* -------------------------------------------------------------------- przyciski */
QPushButton, QToolButton {{
    background: {p.panel}; color: {p.text}; border: 1px solid {p.border};
    border-radius: 8px; padding: 7px 14px;
}}
QPushButton:hover, QToolButton:hover {{ border-color: {p.primary}; }}
QPushButton:pressed {{ background: {p.border}; }}
QPushButton:disabled {{ color: {p.muted}; }}
QPushButton[role="primary"] {{ background: {p.primary}; color: {p.on_primary}; border: none; font-weight: 700; }}
QPushButton[role="success"] {{ background: {p.success}; color: {p.on_primary}; border: none; font-weight: 700; }}
QPushButton[role="danger"] {{ background: transparent; color: {p.error}; border: 1px solid {p.error}; }}
QPushButton[role="ghost"] {{ background: transparent; border: none; padding: 6px 8px; }}
QPushButton[role="ghost"]:hover {{ background: {p.panel}; }}
QPushButton[role="toggle"] {{ padding: 10px 18px; font-weight: 700; }}
QPushButton[role="toggle"]:checked[kind="expense"] {{ background: {p.error}; color: #FFFFFF; border: none; }}
QPushButton[role="toggle"]:checked[kind="income"] {{ background: {p.success}; color: {p.on_primary}; border: none; }}
QPushButton:focus, QToolButton:focus {{ border: {focus_w} solid {p.accent}; }}

/* ---------------------------------------------------------------- pola edycji */
QLineEdit, QComboBox, QDateEdit, QSpinBox {{
    background: {p.surface}; color: {p.text}; border: 1px solid {p.border};
    border-radius: 8px; padding: 7px 10px; selection-background-color: {p.primary};
    selection-color: {p.on_primary};
}}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus {{ border: {focus_w} solid {p.primary}; }}
QLineEdit[invalid="true"], QComboBox[invalid="true"] {{ border: 2px solid {p.error}; }}
QLineEdit#amountEdit {{ font-size: 26px; font-weight: 700; padding: 8px 12px; }}
QComboBox::drop-down, QDateEdit::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{
    background: {p.surface}; color: {p.text}; border: 1px solid {p.border};
    selection-background-color: {p.primary}; selection-color: {p.on_primary}; outline: none;
}}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border-radius: 4px; border: 1px solid {p.border}; background: {p.surface}; }}
QCheckBox::indicator:checked {{ background: {p.primary}; border-color: {p.primary}; }}
QCheckBox:focus {{ color: {p.primary}; }}
QLabel[cls="error"], QLabel#error {{ color: {p.error}; font-size: 12px; }}
QLabel[cls="fieldLabel"] {{ color: {p.muted}; font-size: 12px; font-weight: 600; }}
QLabel#preview {{ background: {p.panel}; border-radius: 8px; padding: 8px 12px; }}

/* -------------------------------------------------------------------- karty */
QFrame[cls="card"] {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: 14px; }}
QFrame[cls="card"]:focus {{ border: {focus_w} solid {p.primary}; }}
QLabel[cls="cardTitle"] {{ color: {p.muted}; font-size: 12px; font-weight: 700; letter-spacing: 1px; }}
QLabel[cls="sectionTitle"] {{ color: {p.primary}; font-size: 15px; font-weight: 800; }}
QLabel[cls="bigValue"] {{ font-size: 30px; font-weight: 800; }}
QLabel[cls="caption"] {{ color: {p.muted}; font-size: 12px; }}

/* ------------------------------------------------------------------ tabele */
QTableView, QTableWidget {{
    background: {p.surface}; alternate-background-color: {p.bg}; color: {p.text};
    border: 1px solid {p.border}; border-radius: 10px; gridline-color: transparent;
    selection-background-color: {p.primary}; selection-color: {p.on_primary};
}}
QTableView:focus, QTableWidget:focus {{ border: {focus_w} solid {p.primary}; }}
QTableView::item, QTableWidget::item {{ padding: 4px 8px; }}
QHeaderView::section {{
    background: {p.panel}; color: {p.muted}; border: none; padding: 8px;
    font-weight: 700; font-size: 12px;
}}
QTableCornerButton::section {{ background: {p.panel}; border: none; }}

/* ------------------------------------------------------------ paski postępu */
QProgressBar {{ background: {p.panel}; border: none; border-radius: 6px; height: 12px; text-align: center; color: transparent; }}
QProgressBar::chunk {{ border-radius: 6px; background: {p.success}; }}
QProgressBar[level="warn"]::chunk {{ background: {p.warning}; }}
QProgressBar[level="over"]::chunk {{ background: {p.error}; }}

/* ---------------------------------------------------------- przewijanie, menu */
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {p.border}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {p.primary}; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {p.border}; border-radius: 4px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QMenuBar {{ background: {p.surface}; color: {p.text}; border-bottom: 1px solid {p.border}; }}
QMenuBar::item {{ padding: 6px 12px; background: transparent; }}
QMenuBar::item:selected {{ background: {p.panel}; }}
QMenu {{ background: {p.surface}; color: {p.text}; border: 1px solid {p.border}; padding: 4px; }}
QMenu::item {{ padding: 6px 24px 6px 16px; border-radius: 6px; }}
QMenu::item:selected {{ background: {p.primary}; color: {p.on_primary}; }}
QMenu::separator {{ height: 1px; background: {p.border}; margin: 4px 8px; }}

/* -------------------------------------------------------------- powiadomienia */
QLabel#toast {{
    background: {p.panel}; color: {p.text}; border-radius: 10px; padding: 12px 16px;
    border-left: 5px solid {p.accent};
}}
QLabel#toast[severity="warning"] {{ border-left-color: {p.warning}; }}
QLabel#toast[severity="error"] {{ border-left-color: {p.error}; }}
QLabel#toast[severity="success"] {{ border-left-color: {p.success}; }}
QTextBrowser {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: 10px; padding: 8px; }}
"""
