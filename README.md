# 🐷 Skarbonka: menedżer finansów w trybie tekstowym

Projekt na przedmiot **Komunikacja Człowiek-Komputer**, zadanie 1 (aplikacja w trybie tekstowym).
Aplikacja pozwala prowadzić budżet domowy: rejestrować wydatki i przychody, pilnować
miesięcznych limitów, analizować statystyki na wykresach i przeliczać waluty po kursach NBP.
Działa w terminalu, obsługa odbywa się strzałkami, skrótami klawiszowymi lub myszą.

## Uruchomienie

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m skarbonka            # lub: .venv/bin/skarbonka
```

Opcje: `--no-splash` (bez ekranu powitalnego), `--db PLIK` (inna baza), `--empty`
(pierwsze uruchomienie bez danych demonstracyjnych).

Testy: `.venv/bin/pytest` (logika, architektura i testy interfejsu przez Textual Pilot).

Wymagania: Python 3.11+, terminal z obsługą kolorów i Unicode (np. GNOME Terminal,
Windows Terminal, iTerm2), zalecany rozmiar min. 110 x 32 znaki.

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
  Widok     │  view/tui  (Textual)            view/gui  (zadanie 2)             │
            │   app.py, panes/, screens/,      ten sam kontroler,               │
            │   widgets/                       inny zestaw widgetów             │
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
* **Widok** (`skarbonka/view/tui`): Textual. Subskrybuje `EventBus` i aktualizuje swoje
  widgety. Nie zawiera logiki biznesowej.

**Przejście do trybu graficznego (zadanie 2):** wystarczy dodać `skarbonka/view/gui`, który
dostaje ten sam obiekt `AppController` (patrz `view/base.py`). Ponieważ cały stan
(dane, wybrany okres, historia cofania, ustawienia) jest w kontrolerze i modelu,
przełączanie trybu tekstowy/graficzny nie traci danych.

## Odświeżanie tylko zmienionych elementów

Kontroler publikuje zdarzenie opisujące *dokładnie* co się zmieniło, a każda sekcja sama
decyduje, co przerysować:

| Zdarzenie | Co jest aktualizowane |
|---|---|
| dodanie transakcji | jeden nowy wiersz tabeli (`add_row`), karta sumy (animowana zmiana liczby), pasek budżetu *tylko tej kategorii*, saldo kont |
| edycja transakcji | tylko komórki, których wartość się zmieniła (`update_cell`) |
| usunięcie | jeden wiersz (`remove_row`) i dotknięte podsumowania |
| zmiana limitu budżetu | jeden widget `BudgetBar` i linia podsumowania |
| zmiana miesiąca | wartości istniejących pasków i kart, bez przebudowy widgetów |
| nowe kursy NBP | komórki tabeli kursów (`update_cell`) |
| sekcja niewidoczna (np. Statystyki) | tylko flaga `dirty`; przeliczenie przy pokazaniu |

Test `test_add_transaction_updates_only_affected_widgets` sprawdza, że po dodaniu
transakcji widgety budżetów to wciąż te same obiekty (nie zostały przebudowane).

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
  view/base.py             kontrakt widoku (dla TUI i przyszłego GUI)
  view/tui/                app.py, theme.tcss, panes/, screens/, widgets/
tests/                     test_model, test_controller, test_architecture, test_tui
```
