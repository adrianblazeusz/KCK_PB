# 🐷 Skarbonka: menedżer finansów w trybie tekstowym i graficznym

Projekt na przedmiot **Komunikacja Człowiek-Komputer**:
* **zadanie 1:** aplikacja w trybie tekstowym (Textual),
* **zadanie 2:** ta sama logika w trybie graficznym (PySide6 / Qt) z przełączaniem trybów
  w trakcie pracy, bez utraty danych.

Aplikacja pozwala prowadzić budżet domowy: rejestrować wydatki i przychody, pilnować
miesięcznych limitów, analizować statystyki na wykresach i przeliczać waluty po kursach NBP.

## Uruchomienie

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m skarbonka              # start w trybie tekstowym
.venv/bin/python -m skarbonka --ui gui     # start w trybie graficznym
```

**`F12` przełącza tryb w każdej chwili** (tekstowy ⇄ graficzny). Opcje: `--no-splash`
(bez ekranu powitalnego), `--db PLIK` (inna baza), `--empty` (pierwsze uruchomienie bez
danych demonstracyjnych).

Testy: `.venv/bin/pytest` (logika, architektura, testy TUI przez Textual Pilot, testy GUI
na platformie Qt `offscreen` oraz test przełączania trybów).

Wymagania: Python 3.11+, terminal z obsługą kolorów i Unicode (np. GNOME Terminal,
Windows Terminal, iTerm2), zalecany rozmiar min. 110 x 32 znaki; dla trybu graficznego
środowisko okienkowe (X11/Wayland, Windows, macOS).

## Przełączanie trybów bez utraty danych (zadanie 2)

```
          ┌─────────── __main__.run() ───────────┐
          │  ctrl = AppController(...)  (raz)    │
          │                                      │
          │   ┌──────────┐  F12   ┌──────────┐   │
          │   │   TUI    │ ─────► │   GUI    │   │
          │   │ Textual  │ ◄───── │ PySide6  │   │
          │   └──────────┘  F12   └──────────┘   │
          │        ten sam obiekt ctrl           │
          └──────────────────────────────────────┘
```

Model i kontroler powstają **jeden raz**. Widok kończy działanie, zwracając nazwę
następnego trybu (`"gui"` / `"tui"`), a pętla w `__main__.py` uruchamia drugi widok
z **tym samym obiektem kontrolera**. Zachowane zostają:

* wszystkie dane (SQLite) i ustawienia (wspólny motyw, format daty, waluta...),
* wybrany miesiąc (`ctrl.period_offset`),
* otwarta sekcja (`ctrl.ui_state`),
* **historia cofania**: operację wykonaną w trybie tekstowym można cofnąć `Ctrl+Z` w graficznym.

Pilnuje tego test `test_switch_tui_to_gui_and_back_keeps_state`. Kontroler i model nie
zmieniły się przy dodaniu GUI (poza dwoma metodami pomocniczymi wspólnymi dla obu widoków),
co potwierdza, że architektura MVC spełnia swoje zadanie.

## Tryb graficzny: co daje więcej niż tekstowy

| Element | Tryb tekstowy | Tryb graficzny |
|---|---|---|
| Nawigacja | menu boczne, `1`-`6`, strzałki | menu boczne, pasek menu, `Ctrl+1`-`6`, mysz |
| Wykresy | bloki Unicode | QtCharts: kolumny, pierścienie z podświetlaniem, podpowiedzi po najechaniu |
| Data w formularzu | tekst ze skrótami (`wczoraj`, `-3`) | kalendarz + przyciski *Dziś* / *Wczoraj* |
| Opis transakcji | pole tekstowe | podpowiedzi z wcześniejszych wpisów (QCompleter) |
| Lista transakcji | DataTable | model Qt z sortowaniem po kliknięciu, menu kontekstowe |
| Import/eksport | ścieżka wpisywana ręcznie | systemowe okna wyboru pliku |
| Powiadomienia | toasty Textual | animowane toasty (zanikanie) |
| Ekran powitalny | animacja ASCII | animacja QPainter (moneta wpada do świnki) |

Skróty w GUI: `Ctrl+N` wydatek, `Ctrl+I` przychód, `Ctrl+Z` cofnij, `Ctrl+F` szukaj,
`Alt+←/→` miesiąc, `F5` kursy walut, `F1` pomoc, `F12` tryb tekstowy, `Ctrl+Q` wyjście.

## Specyfikacja wymagań

### Wymagania funkcjonalne

| ID | Wymaganie |
|---|---|
| F1 | Dodawanie, edycja i usuwanie transakcji (typ, kwota, waluta, data, kategoria, konto, opis). |
| F2 | Cofanie ostatnich operacji (`Ctrl+Z`, do 50 kroków): dodanie, edycja, usunięcie, zmiana budżetu. |
| F3 | Lista transakcji z wyszukiwaniem na żywo, filtrami (okres, typ, kategoria, konto) i sortowaniem. |
| F4 | Pulpit: przychody, wydatki i bilans okresu, salda kont, alerty budżetowe, ostatnie transakcje, wykres dzienny. |
| F5 | Budżety miesięczne dla kategorii z trzema poziomami: w normie, blisko limitu (próg konfigurowalny), przekroczony. |
| F6 | Statystyki: wykres kolumnowy trendu (3/6/12 mies.), struktura wydatków i przychodów, 5 największych wydatków. |
| F7 | Kursy walut z API NBP (pobierane w tle), kalkulator walutowy, transakcje w walutach obcych przeliczane na PLN. |
| F8 | Transakcje cykliczne (co tydzień / miesiąc / rok) księgowane automatycznie przy starcie. |
| F9 | Nawigacja między okresami rozliczeniowymi (`[`, `]`, `0`), miesiąc może zaczynać się w dowolnym dniu (np. w dniu wypłaty). |
| F10 | Zarządzanie kategoriami (z ikonami) i kontami. |
| F11 | Eksport CSV, kopia zapasowa JSON, import z CSV (dopisanie) i JSON (przywrócenie). |
| F12 | Ustawienia: 11 motywów kolorów (w tym wysoki kontrast), waluta domyślna, format daty, próg ostrzeżeń, animacje, ekran powitalny, potwierdzanie usuwania. |

### Wymagania niefunkcjonalne

| ID | Wymaganie |
|---|---|
| N1 | Architektura MVC: model i kontroler nie zależą od biblioteki interfejsu (sprawdza to test `test_architecture.py`). |
| N2 | Odświeżanie tylko zmienionych elementów widoku (opis niżej). |
| N3 | Trwałość danych: SQLite (`~/.local/share/skarbonka/data.db`), ustawienia w `settings.json`. |
| N4 | Praca offline: kursy walut zapisywane w bazie, czytelny komunikat przy braku sieci. |
| N5 | Kwoty liczone w groszach (liczby całkowite), bez błędów zaokrągleń. |
| N6 | Dostępność: pełna obsługa klawiaturą, informacja nigdy nie jest przekazywana samym kolorem (▲▼, ✓ ! ✗), motyw wysokiego kontrastu. |

## Architektura

```
            ┌──────────────────────────── skarbonka ────────────────────────────┐
            │                                                                   │
  Widok     │  view/tui  (Textual)            view/gui  (PySide6)               │
            │   app.py, panes/, screens/,      app.py, pages/, dialogs,         │
            │   widgets/       view/common.py  widgets, charts, style           │
            │        │  ▲                                                       │
            │ wywołuje│  │ zdarzenia (Observer)                                 │
            │        ▼  │                                                       │
  Kontroler │  controller/app_controller.py   przypadki użycia, walidacja,      │
            │                                  cofanie, stan (okres, ustawienia)│
            │        │                                                          │
            │        ▼                                                          │
  Model     │  model/  entities, repository (SQLite), services (statystyki,     │
            │          budżety, cykliczne), currency (NBP), importexport,       │
            │          settings, events (EventBus)                              │
            └───────────────────────────────────────────────────────────────────┘
```

* **Model** (`skarbonka/model`): encje (dataclasses), repozytorium SQLite, logika biznesowa,
  klient API NBP, import/eksport. Zero zależności od interfejsu.
* **Kontroler** (`skarbonka/controller`): jedyne API dla widoków. Waliduje dane z formularzy
  (błędy przypisane do pól), wykonuje operacje, prowadzi historię cofania i publikuje
  zdarzenia (`TransactionAdded`, `TransactionUpdated`, `BudgetChanged`, `PeriodChanged`...).
  Zwraca gotowe do wyświetlenia obiekty DTO (`TxRow`).
* **Widoki** (`skarbonka/view/tui`: Textual, `skarbonka/view/gui`: PySide6). Każdy
  subskrybuje `EventBus` i aktualizuje swoje widgety; żaden nie zawiera logiki biznesowej.
  Oba mają tę samą strukturę (sekcja = klasa z `refresh_all` i `on_model_event`).
* **Wspólne elementy widoków** (`skarbonka/view/common.py`): lista sekcji, nazwy motywów,
  opisy formularzy (`FormSpec`), które TUI i GUI renderują każdy po swojemu.

## Odświeżanie tylko zmienionych elementów

Kontroler publikuje zdarzenie opisujące *dokładnie* co się zmieniło, a każda sekcja sama
decyduje, co przerysować:

| Zdarzenie | Tryb tekstowy (Textual) | Tryb graficzny (Qt) |
|---|---|---|
| dodanie transakcji | jeden wiersz (`add_row`), karty sum (animacja), pasek budżetu *tylko tej kategorii*, salda | `beginInsertRows` jednego wiersza modelu, karty (animowany licznik), jeden `BudgetRow`, jeden słupek wykresu dziennego (`QBarSet.replace`) |
| edycja transakcji | tylko zmienione komórki (`update_cell`) | `dataChanged` tylko dla zmienionych kolumn |
| usunięcie | jeden wiersz (`remove_row`) | `beginRemoveRows` jednego wiersza |
| zmiana limitu budżetu | jeden `BudgetBar` | jeden `BudgetRow` |
| zmiana miesiąca | wartości istniejących pasków i kart | wartości istniejących wierszy, słupki trendu przez `replace` |
| nowe kursy NBP | komórki tabeli (`update_cell`) | tylko komórki o innej treści |
| sekcja niewidoczna | flaga `dirty`, przeliczenie przy pokazaniu | flaga `dirty`, przeliczenie przy pokazaniu |

Testy `test_add_transaction_updates_only_affected_widgets` (TUI),
`test_add_and_undo_update_only_affected_widgets` i `test_edit_changes_only_modified_cells`
(GUI: edycja opisu zgłasza zmianę wyłącznie kolumny "Opis") pilnują tej zasady.

## Obsługa (skrót)

| Klawisz | Działanie |
|---|---|
| `↑` `↓`, `Enter` / `→`, `Esc` | menu, wejście do sekcji, powrót do menu |
| `1`...`6` | szybki skok do sekcji |
| `a` / `i` | nowy wydatek / przychód (z każdego miejsca) |
| `e` / `Enter`, `d` / `Delete` | edycja / usunięcie zaznaczonej transakcji |
| `Ctrl+Z` | cofnij |
| `[` `]` `0` | poprzedni / następny / bieżący miesiąc |
| `/`, `s`, `x` | szukaj, sortuj, wyczyść filtry |
| `r` (Waluty) | pobierz kursy NBP |
| `Ctrl+P` | paleta poleceń |
| `F1` | pomoc |

W formularzu datę można wpisać skrótem (`dziś`, `wczoraj`, `-3`, `18.12`), a błędy
pokazują się pod polem już w trakcie pisania. `Enter` zapisuje, `Ctrl+T` przełącza
wydatek/przychód. Dodanie wydatku to minimum: `a`, kwota, `Enter`.

## Zasady UX zastosowane w projekcie

* **Widoczność stanu systemu:** bieżący okres w nagłówku i w menu, pasek statusu listy
  (liczba, suma, sortowanie), wskaźnik pobierania kursów, powiadomienia po każdej akcji.
* **Kontrola i swoboda użytkownika:** cofanie, `Esc` zamyka każde okno, potwierdzenie przed
  usunięciem (domyślnie zaznaczone "Anuluj").
* **Zapobieganie błędom:** walidacja w locie, kategorie filtrowane wg typu, podgląd transakcji
  przed zapisem, rozsądne wartości domyślne (dzisiejsza data, ostatnio używana kategoria).
* **Spójność:** te same kolory i symbole w całej aplikacji (▲ zielony przychód, ▼ czerwony wydatek).
* **Rozpoznawanie zamiast przypominania:** skróty widoczne w stopce i menu, paleta poleceń, pomoc `F1`.
* **Elastyczność:** obsługa myszą dla początkujących, skróty i paleta dla zaawansowanych.
* **Estetyka:** animowany ekran powitalny ASCII, duże cyfry w kartach, wykresy z bloków Unicode, motywy.

## Struktura katalogów

```
skarbonka/
  __main__.py              start aplikacji, składanie Model + Controller + View
  model/                   entities, repository, services, currency, importexport, settings, events, demo
  controller/              app_controller, validation
  view/base.py             kontrakt widoku (wspólny dla TUI i GUI)
  view/common.py           sekcje, motywy, opisy formularzy: wspólne dla obu widoków
  view/tui/                app.py, theme.tcss, panes/, screens/, widgets/
  view/gui/                app.py, style.py, widgets.py, charts.py, dialogs.py, splash.py, pages/
tests/                     test_model, test_controller, test_architecture, test_tui, test_gui
```
