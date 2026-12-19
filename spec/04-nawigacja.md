# 4. Diagramy nawigacji

[← Spis treści](README.md)

## 4.1 Mapa ekranów (architektura informacji)

Grube linie to nawigacja główna (zawsze dostępna). Cienkie linie to przejście w głąb
(stos). Linie przerywane to arkusze i dialogi modalne (zamykane gestem w dół, `Esc`,
przyciskiem „Anuluj”).

```mermaid
flowchart LR
    subgraph Start
        S01["S-01 Powitanie"] --> S02["S-02 Logowanie / rejestracja"]
    end
    S02 ==> S03

    subgraph Główne["Nawigacja główna (tab bar / sidebar)"]
        S03["S-03 Pulpit"]
        S04["S-04 Transakcje"]
        S09["S-09 Budżety"]
        S11["S-11 Cele"]
        S20["S-20 Więcej (tylko mobile)"]
    end
    S03 === S04 === S09 === S11 === S20

    S04 --> S05["S-05 Szczegóły transakcji"]
    S03 --> S05
    S09 -.-> S10["S-10 Edycja limitu (arkusz)"]
    S11 --> S12["S-12 Szczegóły celu"]
    S20 --> S13["S-13 Rachunki"]
    S20 --> S14["S-14 Raporty"]
    S20 --> S15["S-15 Konta"]
    S20 --> S17["S-17 Gospodarstwo"]
    S20 --> S19["S-19 Ustawienia"]
    S15 --> S16["S-16 Połączenie z bankiem (kreator)"]

    FAB(("+")) -.-> S06["S-06 Szybkie dodawanie (arkusz)"]
    FAB -.->|przytrzymanie| S07["S-07 Skaner paragonu"]
    S07 --> S08["S-08 Weryfikacja paragonu"]
    BELL(("🔔")) --> S18["S-18 Powiadomienia"]
    S03 --> BELL
```

## 4.2 Nawigacja mobile (iOS, Android)

```
┌───────────────────────────┐
│ ‹  Tytuł ekranu      🔔 ⋯ │  ← pasek aplikacji (S-03: przełącznik okresu zamiast tytułu)
│                           │
│                           │
│        treść ekranu       │
│                           │
│                      ╭───╮│
│                      │ + ││  ← FAB „Dodaj”: dotknięcie = S-06, przytrzymanie = menu:
│                      ╰───╯│     Wydatek / Przychód / Skanuj paragon / Przelew między kontami
├─────┬─────┬─────┬────┬────┤
│  ◈  │  ≡  │  ◔  │ ◎  │ ⋯  │  ← tab bar, 5 pozycji, ikona + etykieta (zawsze z tekstem)
│Pulpit│Trans.│Budżety│Cele│Więcej│
└─────┴─────┴─────┴────┴────┘
```

Zasady:
* **Tab bar** jest widoczny na ekranach pierwszego poziomu. W głębszych ekranach (S-05,
  S-12, S-16) znika, a powrót odbywa się strzałką „‹” lub gestem krawędziowym (iOS)
  i przyciskiem wstecz (Android).
* Każda zakładka **pamięta swój stos**: powrót do zakładki przywraca ostatni ekran i pozycję
  przewinięcia. Ponowne dotknięcie aktywnej zakładki przewija ją do góry, a następne
  wraca do korzenia.
* **Arkusze** (S-06, S-10, filtry) mają uchwyt, zamykają się gestem w dół i nie gubią
  wpisanych danych: przy zamknięciu z niezapisanymi zmianami aplikacja pyta
  „Odrzucić zmiany?”.
* **Przełącznik okresu** („‹ Grudzień 2026 ›”) jest wspólny dla S-03, S-04, S-09 i S-14,
  tak jak w prototypie. Zmiana w jednym miejscu obowiązuje we wszystkich.
* Kolejność fokusu czytnika ekranu: pasek aplikacji → treść → FAB → tab bar.

## 4.3 Nawigacja web (≥ 1024 px) i tablet

```
┌──────────────┬──────────────────────────────────────────────────────┐
│ 🐷 Skarbonka │  Pulpit                     ‹ Grudzień 2026 ›   🔔  ⌘K │
│              │  Podsumowanie okresu           [↶ Cofnij] [+ Przychód] [+ Wydatek]
│ ◈ Pulpit     │──────────────────────────────────────────────────────│
│ ≡ Transakcje │                                                      │
│ ◔ Budżety    │                       treść                          │
│ ◎ Cele       │                (siatka 12 kolumn, max 1200 px)       │
│ ▦ Rachunki   │                                                      │
│ ▥ Raporty    │                                                      │
│ ¤ Konta      │                                                      │
│ ☺ Gospodarstwo│                                                     │
│──────────────│                                                      │
│ ⚙ Ustawienia │                                                      │
│ [awatar] Ola │                                                      │
└──────────────┴──────────────────────────────────────────────────────┘
```

* Sidebar ma 248 px i można go zwinąć do 72 px (same ikony z podpowiedziami) skrótem
  `Ctrl+B` lub przyciskiem. Stan jest zapamiętywany.
* Od 600 do 1023 px (tablet) sidebar jest zwinięty do ikon. Poniżej 600 px layout przechodzi
  na tab bar, jak na mobile.
* Szczegóły transakcji na web otwierają się w **panelu bocznym** (420 px) obok listy,
  a nie w nowym ekranie, więc lista zostaje widoczna.
* Adres URL odzwierciedla stan: `/transakcje?okres=2026-12&kategoria=jedzenie&q=biedronka`.
  Przyciski Wstecz i Dalej przeglądarki działają.

## 4.4 Deep linki

| Link | Ekran | Użycie |
|---|---|---|
| `skarbonka://dodaj?typ=wydatek` | S-06 | widżet, skrót z ikony |
| `skarbonka://skanuj` | S-07 | skrót z ikony |
| `skarbonka://transakcja/{id}` | S-05 | powiadomienia „Do przejrzenia” |
| `skarbonka://budzety?kategoria={id}` | S-09 (przewinięty do kategorii) | alert budżetowy |
| `skarbonka://rachunki/{id}` | S-13 | przypomnienie o rachunku |
| `skarbonka://cele/{id}` | S-12 | powiadomienie o celu |
| `https://skarbonka.app/z/{token}` | ekran zaproszenia (FL-05) | zaproszenie do gospodarstwa (universal link / app link) |
| `skarbonka://bank/powrot?state=…` | S-16 krok 3 | powrót z autoryzacji banku |

Gdy użytkownik nie jest zalogowany, link jest zapamiętywany i realizowany po zalogowaniu.

## 4.5 Gesty (mobile)

| Gest | Miejsce | Działanie | Alternatywa bez gestu |
|---|---|---|---|
| Przesunięcie wiersza w lewo | S-04 | Usuń (Ukryj dla bankowych) | menu ⋯ w wierszu, S-05 |
| Przesunięcie wiersza w prawo | S-04 | Zmień kategorię | S-05 |
| Pociągnij w dół | S-03, S-04, S-15 | synchronizacja | przycisk „Odśwież” w menu ⋯ |
| Przesunięcie poziome na pulpicie | karty kont | przełączanie kont | strzałki przy karcie |
| Przytrzymanie FAB | wszędzie | menu dodawania | pozycje w S-06 |
| Przeciągnięcie arkusza w dół | arkusze | zamknięcie | przycisk „Anuluj” |

## Skróty klawiszowe (web)

Skróty zachowano z prototypu (zadania 1 i 2), więc użytkownik desktopu nie musi uczyć się
ich od nowa. Lista pod `?` i w palecie poleceń.

| Skrót | Działanie |
|---|---|
| `Ctrl+K` | paleta poleceń / wyszukiwanie globalne |
| `Ctrl+N` / `N` | nowy wydatek |
| `Ctrl+I` / `I` | nowy przychód |
| `Ctrl+Z` | cofnij ostatnią operację |
| `Ctrl+F` / `/` | szukaj w transakcjach |
| `G` potem `P` / `T` / `B` / `C` / `R` | przejdź do: Pulpit / Transakcje / Budżety / Cele / Raporty |
| `Alt+←` / `Alt+→` | poprzedni / następny okres |
| `↑` `↓` `Enter` | poruszanie po liście i otwarcie szczegółów |
| `E` / `Delete` | edytuj / usuń zaznaczoną transakcję |
| `Esc` | zamknij panel, arkusz lub dialog |
| `Ctrl+B` | zwiń / rozwiń sidebar |
| `?` | lista skrótów |
