# 8. Wdrożenie, testy akceptacyjne i odbiór

[← Spis treści](README.md)

## 8.1 Etapy

```mermaid
gantt
    title Skarbonka Plus: harmonogram (tygodnie od podpisania umowy)
    dateFormat YYYY-MM-DD
    axisFormat %d.%m
    section E0 Przygotowanie
    Wybór agregatora i OCR, umowy, DPIA      :e0a, 2027-01-04, 3w
    Wywiady z personami, test makiet         :e0b, 2027-01-04, 2w
    section E1 Fundament
    Core TS, backend, auth, synchronizacja   :e1, after e0a, 6w
    section E2 Rdzeń (MVP)
    Transakcje, budżety, pulpit, offline     :e2, after e1, 6w
    section E3 Bank i gospodarstwo
    PSD2, deduplikacja, gospodarstwo, role   :e3, after e2, 6w
    section E4 Rozszerzenia
    Cele, rachunki, paragony OCR, raporty    :e4, after e3, 6w
    section E5 Jakość i premiera
    Audyt WCAG, pentest, beta 200 osób       :e5, after e4, 4w
    Premiera 1.0                             :milestone, after e5, 0d
```

| Etap | Wynik (do odbioru) | Wymagania |
|---|---|---|
| E0 | wybrani dostawcy, DPIA, raport z wywiadów, poprawione makiety | N-06, N-14 |
| E1 | logowanie, 2FA, synchronizacja offline, pipeline CI/CD, OpenAPI | F-01, F-02, F-27, N-04, N-10, N-12 |
| E2 | wersja wewnętrzna: transakcje, kategorie, budżety, pulpit, waluty | F-03 do F-09, F-13 do F-15, F-28 |
| E3 | beta zamknięta (20 osób): bank i gospodarstwo | F-10 do F-12, F-16, F-17 |
| E4 | wersja z pełnym zakresem 1.0 | F-18, F-20 do F-22, F-24 do F-26, F-29, F-30 |
| E5 | raport audytu WCAG i pentestu (0 krytycznych), beta publiczna, publikacja w sklepach | N-01 do N-14 |

Każdy etap kończy się demonstracją na urządzeniach referencyjnych i testami akceptacyjnymi
z sekcji 8.2.

## 8.2 Scenariusze testów akceptacyjnych

| ID | Scenariusz | Oczekiwany wynik | Wym. |
|---|---|---|---|
| T-01 | Nowy użytkownik instaluje aplikację, zakłada konto e-mailem, pomija wszystkie kroki onboardingu | trafia na pulpit w stanie pustym z dwiema akcjami; ustawienia domyślne PLN i dzień 1. | F-01, F-03 |
| T-02 | 5 razy błędne hasło; potem poprawne po 15 min; logowanie na nowym telefonie z 2FA | blokada z godziną; po 15 min wejście; na nowym urządzeniu prośba o kod | F-01, F-02 |
| T-03 | Z pulpitu dodanie wydatku 12,50 zł „Kawa” z podpowiedzianą kategorią | ≤ 3 dotknięcia, ≤ 5 s (mediana z 10 prób, 5 osób); snackbar z „Cofnij”; zmienia się tylko karta bezpiecznej kwoty, wiersz i pasek kategorii | F-04 |
| T-04 | Usunięcie transakcji, „Cofnij” po 5 s; usunięcie innej i przywrócenie z kosza po 2 dniach | transakcja wraca w to samo miejsce; kosz przywraca z oryginalną datą | F-05 |
| T-05 | Wydatek 49,99 € z datą w sobotę | kurs NBP z piątku zapisany; na liście „-49,99 € (-212,46 zł)” | F-06 |
| T-06 | Podział paragonu 100 zł na 70 zł Jedzenie i 25 zł Chemia | „Zostało do przypisania: 5,00 zł”, zapis zablokowany do wyrównania | F-07 |
| T-07 | 10 000 transakcji; wyszukanie „>100 biedronka” | wyniki ≤ 200 ms; przewijanie płynne (≥ 55 kl./s na urządzeniu referencyjnym) | F-08, N-01 |
| T-08 | Dwukrotna ręczna zmiana kategorii sprzedawcy „Rossmann” | pytanie o regułę; kolejne transakcje Rossmann kategoryzowane automatycznie | F-09 |
| T-09 | Połączenie banku w środowisku testowym agregatora; anulowanie w banku; ponowne połączenie | anulowanie: komunikat, brak zmian; sukces: import w tle, powiadomienie z liczbą transakcji | F-10, F-11 |
| T-10 | Ręczny wpis 56,14 zł, następnego dnia ta sama transakcja z banku | jedna transakcja z oznaczeniem „Połączono z bankiem”; można rozłączyć | F-11 |
| T-11 | Limit 300 zł, wydatki 250 zł, potem 70 zł | push przy 80% (raz), push przy 100% (raz); pasek ! potem ✗ z tekstem | F-13, F-15 |
| T-12 | Rozpisanie bezpiecznej kwoty dziennie | składniki sumują się do pokazanej kwoty; zgodność z wzorem F-14 na 5 przypadkach testowych | F-14 |
| T-13 | Zaproszenie Kasi jako członka; Kasia akceptuje; drugi raz ten sam link | Kasia widzi wspólne dane; drugi raz komunikat „Zaproszenie wygasło” | F-16 |
| T-14 | Kasia ma konto prywatne; Marek przegląda transakcje | Marek nie widzi transakcji z konta prywatnego ani w liście, ani w sumach | F-17 |
| T-15 | Cel 6 000 zł do 30.06, wpłaty 200 zł/mies. | status „zagrożony” i propozycja kwoty miesięcznej; po osiągnięciu animacja (pomijalna) | F-18 |
| T-16 | Skan 20 paragonów z zestawu testowego (różne sklepy, oświetlenie) | ≥ 18 z poprawną kwotą i datą bez edycji; dopasowanie do transakcji bankowej bez duplikatu | F-20 |
| T-17 | Rachunek „Czynsz” co miesiąc, termin za 3 dni; potem transakcja bankowa 1 800 zł | przypomnienie o 9:00; rachunek oznaczony sam jako zapłacony | F-22 |
| T-18 | Raport 6 mies.; przełączenie wykresu na tabelę; eksport CSV i otwarcie w Excelu | tabela zawiera te same dane; polskie znaki poprawne, kwoty jako liczby | F-24, F-26 |
| T-19 | Tryb samolotowy: dodanie 3 transakcji, zamknięcie aplikacji, włączenie sieci | po uruchomieniu zmiany wysłane, brak duplikatów (Idempotency-Key), pasek offline znika | F-27 |
| T-20 | Ciemny motyw, wysoki kontrast, tekst systemowy 200% | wszystkie ekrany czytelne, bez obciętych treści i przewijania poziomego | F-28 |
| T-21 | „Pobierz moje dane”; „Usuń konto” i anulowanie w 10. dniu | ZIP z kompletem danych; konto przywrócone | F-30 |
| T-22 | Web: tylko klawiatura, dodanie wydatku i przejście do budżetów | możliwe w całości skrótami (`N`, `G B`), fokus zawsze widoczny | F-32, N-07 |
| T-23 | VoiceOver (iOS) i TalkBack: dodanie wydatku i odczyt budżetu | każdy element ma nazwę; kwoty i statusy czytane w pełni („przekroczony”) | N-07 |

## 8.3 Kryteria odbioru wersji 1.0

1. Wszystkie wymagania **M** zrealizowane i potwierdzone testami T-xx. Wymagania **S**:
   co najmniej 80% (lista uzgodniona przed E4).
2. 0 błędów krytycznych i wysokich, maks. 10 średnich (z planem naprawy).
3. Audyt WCAG 2.1 AA i test penetracyjny bez ustaleń krytycznych i wysokich.
4. Metryki N-01 i N-02 spełnione na urządzeniach referencyjnych.
5. Test użyteczności: 5 osób na personę, SUS ≥ 80, czas dodania wydatku zgodny z T-03.
6. Przekazana dokumentacja:
   * kod źródłowy z historią,
   * OpenAPI,
   * instrukcja wdrożenia,
   * runbooki,
   * zaktualizowane makiety (stan „as built”).

## 8.4 Ryzyka

| Ryzyko | P-stwo | Wpływ | Działanie |
|---|---|---|---|
| Agregator nie obsługuje banku persony (np. mniejszy bank spółdzielczy) | średnie | wysoki | wymóg pokrycia w wyborze (E0); import CSV jako alternatywa w F-26 |
| Słaba jakość OCR polskich paragonów termicznych | średnie | średni | zestaw testowy 200 paragonów w E0; próg pewności i weryfikacja S-08 |
| Wygasanie zgód PSD2 zniechęca użytkowników | wysokie | średni | przypomnienia F-12, odnowienie w 2 dotknięciach |
| Konflikty synchronizacji w gospodarstwie | niskie | średni | scalanie per pole, dialog tylko dla kwoty (FL-10) |
| Zmiany regulacyjne (PSD3 / FIDA) | niskie | wysoki | warstwa adaptera agregatora, przegląd prawny co pół roku |
| Przekroczenie budżetu projektu | średnie | wysoki | MoSCoW: wymagania C i S jako pierwsze do przesunięcia na 1.x |

## Kwestie otwarte

Do decyzji zamawiającego przed rozpoczęciem E1:

1. Ostateczny wybór agregatora PSD2 i usługi OCR (kryteria: 7.4).
2. Cena wersji Plus i zakres wersji darmowej (propozycja: 1.2).
3. Czy wersja web ma być dostępna od 1.0, czy od 1.1 (wpływ na E2 do E4: około 25% pracy
   frontendu).
4. Nazwa handlowa i domena (`skarbonka.app` w specyfikacji jest robocza).
