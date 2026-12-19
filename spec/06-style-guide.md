# 6. Style guide

[← Spis treści](README.md) · Wersja wizualna: [design/style-guide.html](design/style-guide.html) ·
Wartości: [design/tokens.css](design/tokens.css)

Charakter marki: **przyjazna, spokojna, konkretna.**
* Bursztyn Skarbonki (z prototypu) daje ciepło.
* Duże liczby dają pewność.
* Dużo powietrza daje spokój.

Unikamy czerwieni jako koloru „straszenia”. Czerwień oznacza wyłącznie wydatek lub błąd
i zawsze ma znak ▼ albo ✗.

## 6.1 Kolory

Wszystkie pary zweryfikowano według WCAG 2.1. Tekst wymaga ≥ 4,5:1, a elementy UI ≥ 3:1.

### Jasny motyw (domyślny na mobile)

| Token | Wartość | Użycie | Kontrast |
|---|---|---|---|
| `--color-bg` | `#F6F7FB` | tło aplikacji | |
| `--color-surface` | `#FFFFFF` | karty, arkusze, pola | |
| `--color-surface-2` | `#EEF0F6` | tło sekcji, wiersze naprzemienne | |
| `--color-text` | `#1E2230` | tekst główny | 15,8:1 |
| `--color-text-muted` | `#5C6378` | tekst pomocniczy | 6,0:1 |
| `--color-border` | `#8A91A5` | obrys pól formularza | 3,2:1 |
| `--color-divider` | `#E3E6EE` | separatory (dekoracyjne, bez wymogu kontrastu) | |
| `--color-primary` | `#F9A826` | tło przycisków głównych, FAB, zaznaczenia | |
| `--color-on-primary` | `#1E2230` | tekst na primary | 8,0:1 |
| `--color-primary-text` | `#9A5300` | primary jako kolor tekstu i linków | 5,8:1 |
| `--color-income` | `#1E7F3E` | ▲ przychód, ✓ w normie | 5,1:1 |
| `--color-expense` | `#C62839` | ▼ wydatek, ✗ przekroczony, błąd | 5,6:1 |
| `--color-warning` | `#8F5600` | ! blisko limitu, niepewne pole | 6,0:1 |
| `--color-info` | `#00727D` | informacja, cele | 5,7:1 |
| `--color-focus` | `#2563EB` | pierścień fokusu 2 px + odstęp 2 px | |

### Ciemny motyw (zgodny z prototypem z zadań 1 i 2)

| Token | Wartość | Kontrast z `surface #1B1E29` |
|---|---|---|
| `--color-bg` / `--color-surface` / `--color-surface-2` | `#13151D` / `#1B1E29` / `#262A3A` | |
| `--color-text` | `#E8E6E3` | 13,3:1 |
| `--color-text-muted` | `#9AA0B4` | 6,4:1 |
| `--color-primary` (tło i tekst) | `#F9A826` | 8,4:1 |
| `--color-income` | `#5FD068` | 8,5:1 |
| `--color-expense` | `#FF6B7D` | 6,1:1 |
| `--color-warning` | `#FFB020` | 9,1:1 |
| `--color-info` | `#4DD0E1` | 9,0:1 |
| `--color-border` | `#6B7290` | 3,5:1 |

**Wysoki kontrast:** czarne tło, biały tekst, żółty primary `#FFFF00`, obramowania 2 px
(paleta `CONTRAST` z prototypu, `skarbonka/view/gui/style.py`).

### Kolory kategorii
Osiem barw `--cat-1` … `--cat-8` (żółty, pomarańczowy, różowy, fioletowy, indygo,
niebieski, turkus, zielony) przypisywanych kategoriom po kolei. Kolor kategorii jest
wyłącznie dekoracyjny. Kategorię zawsze identyfikuje ikona i nazwa, a na wykresach dodatkowo
legenda z procentem i tryb tabeli.

### Zasady
1. Kolor semantyczny nigdy nie występuje bez znaku lub tekstu: ▲ ▼ ✓ ! ✗.
2. Kwoty: przychód `income` ze znakiem „+”, wydatek `expense` ze znakiem „-”.
   Salda dodatnie mają kolor tekstu głównego (nie zielony), a ujemne kolor `expense`
   ze znakiem „-”.
3. Maks. jeden przycisk primary na ekran (akcja główna).

## 6.2 Typografia

Krój **Inter** (licencja OFL, pełne polskie znaki, cyfry tabelaryczne). Kwoty w tabelach
mają `font-feature-settings: "tnum"`, dzięki czemu przecinki są w jednej kolumnie.
Na iOS i Androidzie rozmiary skalują się z ustawieniem systemowym (Dynamic Type / sp)
do 200%.

| Token | Rozmiar / interlinia | Grubość | Użycie |
|---|---|---|---|
| `--text-display` | 40 / 48 | 700 | kwota w karcie hero, pole kwoty S-06 |
| `--text-h1` | 28 / 36 | 700 | tytuł ekranu |
| `--text-h2` | 20 / 28 | 600 | tytuł karty, kwoty kart |
| `--text-h3` | 16 / 24 | 600 | nagłówek sekcji, nazwa w wierszu |
| `--text-body` | 16 / 24 | 400 | tekst podstawowy, pola |
| `--text-small` | 14 / 20 | 400 | opisy, metadane wiersza |
| `--text-caption` | 12 / 16 | 500 | osie wykresów, etykiety pól |
| `--text-overline` | 11 / 16 | 700, wersaliki, +0,08 em | NAGŁÓWKI KART (jak „PRZYCHODY” w prototypie) |

Formatowanie liczb (pl-PL, jak w prototypie `model/money.py`):
* kwoty: `1 234,56 zł`, separator tysięcy to twarda spacja,
* waluty obce: `49,99 €`,
* procenty: `82%`,
* daty: `18.12.2026`, w listach relatywnie („Dziś”, „Wczoraj”, „Pon., 15 grudnia”),
* godziny: `14:05`.

## 6.3 Siatka, odstępy, promienie

* **Siatka 4 px**, odstępy z tokenów `--space-1` … `--space-12` (4 do 48 px).
* Mobile: 4 kolumny, margines 16 px, odstęp 12 px.
* Tablet: 8 kolumn, margines 24 px.
* Web: 12 kolumn, maks. 1200 px, odstęp 24 px.
* Wewnątrz kart padding 16 px (mobile) lub 20 px (web), a między kartami 12 lub 16 px.
* Promienie: chip 6, pole i przycisk 10, karta 16, arkusz i modal 24 (górne rogi).
* Cień: `--shadow-1` dla kart, `--shadow-2` dla elementów uniesionych (FAB, menu),
  `--shadow-3` dla arkuszy i dialogów. W ciemnym motywie poziom wyznacza jaśniejsze tło
  (`surface-2`) zamiast cienia.
* Minimalny cel dotyku 48 × 48 px, nawet gdy ikona ma 24 px.

## 6.4 Ikony i ilustracje

* Ikony konturowe 24 px, kreska 1,5 px, zaokrąglone końce (zestaw Phosphor Icons,
  licencja MIT). Wariant wypełniony oznacza tylko aktywną zakładkę.
* Ikony kategorii mają postać emoji w kółku 40 px z tłem w kolorze kategorii o 15% krycia
  (spójne z prototypem, gdzie kategorie mają emoji).
* Ilustracje (stany puste, onboarding, sukces): różowa świnka `--color-pig` z bursztynową
  monetą, płaskie kształty, bez konturów. Są maks. 160 px wysokości i zawsze mają tekst
  alternatywny lub `aria-hidden`, jeśli są dekoracyjne.

## 6.5 Komponenty

Stany wspólne dla interaktywnych komponentów:
* **domyślny**,
* **hover** (web): tło +4% jasności,
* **naciśnięty**: skala 0,98 i tło +8%,
* **fokus**: pierścień `--color-focus` 2 px z odstępem 2 px, widoczny tylko przy
  nawigacji klawiaturą,
* **wyłączony**: krycie 40%, bez cienia, kursor `not-allowed`, dla czytnika `aria-disabled`,
* **ładowanie**: spinner zamiast ikony, etykieta zostaje, a szerokość się nie zmienia.

| ID | Komponent | Specyfikacja |
|---|---|---|
| K-01 | Przycisk | wysokość 48, padding 0 20, promień 10, `text-body-strong`. Warianty: **primary** (tło primary, tekst on-primary), **secondary** (tło surface-2, tekst text), **ghost** (bez tła, tekst primary-text), **danger** (obrys i tekst expense; wypełniony tylko w dialogu potwierdzenia). Ikona 20 px z lewej, odstęp 8 |
| K-02 | Pole tekstowe | etykieta NAD polem (`caption`, zawsze widoczna, nigdy sam placeholder), pole 48 px, obrys border 1 px → primary 2 px przy fokusie. Tekst pomocniczy pod polem (`small`, muted), w stanie błędu ✗ i komunikat w kolorze expense, obrys expense, `aria-invalid` + `aria-describedby` |
| K-03 | Pole kwoty | `text-display`, wyrównanie do prawej na web i do środka na mobile, waluta jako przycisk obok, klawiatura numeryczna z przecinkiem, formatowanie tysięcy na żywo |
| K-04 | Karta | tło surface, promień 16, shadow-1, padding 16. Nagłówek: `overline` w kolorze muted (np. „PRZYCHODY”) + opcjonalna akcja po prawej. **Karta hero**: kwota `display`, pasek postępu 8 px |
| K-05 | Chip | wysokość 32 (cel dotyku 48 przez margines), promień 6. Niewybrany: obrys border. Wybrany: tło primary-soft, obrys primary, ikona ✓. Chip filtra ma „×” do usunięcia |
| K-06 | Nawigacja | tab bar 64 px: ikona 24 + etykieta `caption`; aktywna pozycja ma ikonę wypełnioną, tekst primary-text i wskaźnik 32 × 4 px. Pozycja sidebaru: 44 px, aktywna ma tło primary i tekst on-primary (jak w prototypie GUI) |
| K-07 | Wiersz transakcji | 64 px: ikona kategorii 40, opis (`h3`) i metadane (`small`, muted: „Jedzenie · mBank · 🧾”), kwota po prawej (`h3`, tnum) ze strzałką ▲/▼ w kolorze typu. Separator divider od 72 px |
| K-08 | Pasek budżetu | ikona + nazwa, pasek 8 px z promieniem pełnym (tło surface-2), wypełnienie w kolorze statusu, pod spodem „615 / 1 000 zł · zostało 385 zł”, po prawej „62% ✓”. Przy > 100% pasek pełny i wpis „ponad limit o 15,61 zł”. Animacja szerokości 320 ms przy zmianie |
| K-09 | Przełącznik segmentowy | 2 do 3 segmentów, wysokość 40, aktywny segment w kolorze typu (wydatek: expense-soft + tekst expense, przychód: income-soft + income) |
| K-10 | Karta celu | pierścień 64 px (grubość 8, kolor info), nazwa, „2 400 / 6 000 zł”, status ze znakiem, termin |
| K-11 | Karta konta | logo 32, nazwa, saldo `h2`, stan synchronizacji (`caption`), znacznik „Prywatne” 🔒 |
| K-12 | Arkusz (bottom sheet) | promień górny 24, uchwyt 32 × 4, scrim, wejście 320 ms `ease-emphasized`. Na web staje się dialogiem 480 px wyśrodkowanym |
| K-13 | Snackbar | tło text (odwrócone), tekst surface, maks. 2 linie, akcja „Cofnij” w kolorze primary; 10 s gdy ma akcję, 4 s bez; nad tab barem; `role=status` |
| K-14 | Pasek stanu | pełna szerokość pod paskiem aplikacji, 32 px: offline (surface-2 + ikona chmury), błąd synchronizacji (warning-soft), sukces (income-soft, znika po 3 s) |
| K-15 | Dialog | maks. 400 px, tytuł `h2`, treść `body`, przyciski po prawej: „Anuluj” (secondary) i akcja. Przy akcjach nieodwracalnych domyślny fokus jest na „Anuluj” (jak w prototypie) |
| K-16 | Stan pusty | ilustracja 120 px, tytuł `h3`, jedno zdanie wyjaśnienia, przycisk primary z następnym krokiem |
| K-17 | Skeleton | prostokąty surface-2 z animacją połysku 1,2 s (wyłączona przy ograniczonym ruchu) |
| K-18 | Przełącznik i checkbox | przełącznik 52 × 32, włączony primary; etykieta zawsze po lewej i klikalna |
| K-19 | FAB | 56 × 56, promień 16, primary, ikona „+” 24, shadow-2, 16 px od krawędzi nad tab barem; przy przewijaniu w dół zwija się, nie znika |

## 6.6 Ruch

* Czasy z tokenów:
  * 120 ms: reakcja na dotyk,
  * 200 ms: zmiana stanu,
  * 320 ms: wejście arkuszy i ekranów,
  * 600 ms: licznik kwot, czyli animowana zmiana liczby, jak karty w prototypie.
* Krzywa standardowa `cubic-bezier(.2,0,0,1)`. Elementy wchodzące mają `ease-emphasized`.
* Animacja ma znaczenie, nie zdobi:
  * nowy wiersz wsuwa się i przez 1 s ma tło primary-soft („to się właśnie dodało”),
  * usuwany wiersz zwija się,
  * pasek budżetu płynnie zmienia szerokość.
* `prefers-reduced-motion` lub ustawienie „Ogranicz animacje” wyłącza wszystkie animacje
  poza zmianą krycia ≤ 120 ms.
* Animacja sukcesu celu (świnka podskakuje, moneta wpada) trwa maks. 1,5 s i można ją
  pominąć dotknięciem.

## 6.7 Ton komunikatów

| Zasada | Tak | Nie |
|---|---|---|
| Mów, co się stało i co dalej | „Nie udało się połączyć z bankiem. Twoje dane są bezpieczne. Spróbujemy ponownie za 15 min.” | „Błąd 503” |
| Konkretnie, liczbami | „Zostało 180 zł na 9 dni” | „Uważaj na wydatki!” |
| Bez oceniania | „Przekroczono budżet Rozrywka o 40 zł” | „Znowu przesadziłeś z rozrywką” |
| Krótko, czasownik w przycisku | „Zapisz wydatek”, „Połącz bank” | „OK”, „Dalej” (gdy niejasne) |
| Na „Ty”, bez żargonu | „Pieniądze odłożone na cel” | „Alokacja środków” |
| Liczba mnoga poprawnie | „1 transakcja · 3 transakcje · 5 transakcji” | „5 transakcja(e)” |

Typy komunikatów: informacja (snackbar), ostrzeżenie (pasek stanu albo wiersz „Wymaga
uwagi”), błąd pola (pod polem), błąd blokujący (dialog, tylko gdy użytkownik musi podjąć
decyzję).

## 6.8 Lista kontrolna dostępności (dla każdego ekranu)

- [ ] kontrast tekstu ≥ 4,5:1, elementów UI ≥ 3:1 (oba motywy + wysoki kontrast)
- [ ] cele dotyku ≥ 48 × 48 px, odstęp ≥ 8 px
- [ ] każdy element interaktywny ma nazwę dostępną (np. FAB: „Dodaj transakcję”)
- [ ] kwoty czytane w pełni: „minus pięćdziesiąt sześć złotych czternaście groszy, wydatek”
- [ ] kolejność fokusu zgodna z wizualną, fokus widoczny, brak pułapek fokusu
- [ ] gesty mają alternatywę (menu, przycisk)
- [ ] wykres ma tabelę danych i opis tekstowy („Wydatki rosną od 3 miesięcy, najwięcej w grudniu”)
- [ ] tekst powiększony do 200% bez obcinania i przewijania w poziomie
- [ ] komunikaty dynamiczne ogłaszane (`aria-live`, snackbar `role=status`)
- [ ] brak informacji przekazywanej tylko kolorem
