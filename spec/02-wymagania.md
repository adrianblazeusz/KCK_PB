# 2. Wymagania

[← Spis treści](README.md)

Format wymagań funkcjonalnych: historyjka użytkownika, kryteria akceptacji
(Given / When / Then po polsku: **Zakładając / Gdy / Wtedy**), priorytet MoSCoW,
powiązane ekrany (`S-xx`, [05-ekrany.md](05-ekrany.md)) i przepływy (`FL-xx`, [03-flow.md](03-flow.md)).

## 2.1 Wymagania funkcjonalne

### Konto i bezpieczeństwo

**F-01 Rejestracja i logowanie** · M · S-02 · FL-01
Jako nowy użytkownik chcę założyć konto e-mailem, przez Apple lub Google, aby moje dane
były bezpieczne i dostępne na wielu urządzeniach.
* Zakładając poprawny e-mail i hasło (min. 10 znaków, nie z listy wycieków HIBP), gdy
  użytkownik wybierze „Załóż konto”, wtedy konto powstaje, a na e-mail trafia link
  weryfikacyjny ważny 24 h. Bez weryfikacji można korzystać z aplikacji przez 7 dni.
* Zakładając błędne hasło 5 razy w ciągu 15 min, wtedy logowanie blokuje się na 15 min,
  a komunikat podaje godzinę odblokowania.
* Zakładając zapomniane hasło, gdy użytkownik wybierze „Nie pamiętam hasła”, wtedy dostaje
  link resetu ważny 1 h. Odpowiedź jest identyczna, niezależnie od tego, czy e-mail istnieje.

**F-02 Szybkie i bezpieczne odblokowanie** · M · S-02, S-19
Jako użytkownik chcę odblokowywać aplikację biometrią lub passkeyem, bo finansów nie
chcę pokazywać każdemu, kto weźmie mój telefon.
* Zakładając włączoną blokadę, gdy aplikacja wraca z tła po czasie dłuższym niż ustawiony
  (natychmiast / 1 / 5 / 15 min), wtedy pokazuje ekran blokady z biometrią i zapasowym PIN-em.
* Zakładając aplikację w przełączniku zadań, wtedy jej podgląd jest rozmyty.
* 2FA (TOTP lub passkey) jest wymagane przy logowaniu na nowym urządzeniu w wersji Plus
  i zalecane w wersji darmowej.

**F-03 Pierwsze uruchomienie (onboarding)** · M · S-01 · FL-01
Jako nowa użytkowniczka chcę w mniej niż minutę przygotować aplikację do pracy.
* Onboarding ma maksymalnie 4 kroki: waluta główna, dzień startu okresu, źródło danych
  (bank / ręcznie / import CSV), propozycja budżetów.
* Każdy krok ma „Pomiń”, a ustawienia domyślne to PLN, 1. dzień miesiąca, bez budżetów.
* Propozycja budżetów: po połączeniu banku aplikacja proponuje limity równe średniej
  z 3 ostatnich miesięcy, zaokrąglonej w górę do 50 zł.

### Transakcje

**F-04 Szybkie dodawanie** · M · S-06 · FL-02
Jako Ola chcę dodać wydatek w maksymalnie 3 dotknięciach, inaczej przestanę to robić.
* Zakładając otwarty pulpit, gdy użytkownik dotknie „+”, wtedy w ≤ 300 ms otwiera się
  arkusz z klawiaturą numeryczną, a fokus jest już w polu kwoty.
* Kategoria podpowiada się na podstawie godziny, lokalizacji (jeśli zgoda) i historii.
  Pokazujemy 5 najbardziej prawdopodobnych jako chipy.
* Domyślne: typ wydatek, dzisiejsza data, ostatnio używane konto, waluta główna.
* „Zapisz” jest aktywny od chwili wpisania kwoty > 0. Po zapisie arkusz się zamyka,
  a snackbar pokazuje „Dodano: 12,50 zł · Jedzenie” z przyciskiem „Cofnij” przez 10 s.
* Kwota akceptuje przecinek i kropkę, maks. 2 miejsca po przecinku, zakres 0,01 do
  9 999 999,99.

**F-05 Edycja, usuwanie i cofanie** · M · S-05 · FL-09
* Każdą zmianę (dodanie, edycja, usunięcie, zmianę budżetu) można cofnąć z poziomu
  snackbara przez 10 s, a na web dodatkowo `Ctrl+Z` (historia 50 operacji, jak w prototypie).
* Usunięta transakcja trafia do „Kosza” na 30 dni, skąd można ją przywrócić.
* Transakcji zaimportowanej z banku nie można usunąć, tylko ukryć („Nie licz w budżecie”),
  bo przy kolejnej synchronizacji wróciłaby.

**F-06 Wiele walut** · M · S-06, S-05
* Transakcja ma walutę (wszystkie waluty tabeli A NBP).
* Kwota bazowa liczona jest po kursie średnim NBP z dnia transakcji (dzień roboczy
  poprzedzający, jeśli brak notowania) i zapisywana razem z kursem. Zmiana kursu później
  jej nie zmienia.
* Na liście transakcja pokazuje obie kwoty: „-49,99 € (-212,46 zł)”.

**F-07 Podział transakcji** · S · S-05
* Transakcję można podzielić na 2 do 10 części z różnymi kategoriami. Suma części musi być
  równa kwocie, a różnica jest pokazywana na żywo („Zostało do przypisania: 12,30 zł”).

**F-08 Lista transakcji** · M · S-04
* Lista jest pogrupowana po dniach (nagłówek z datą i sumą dnia) i ładowana porcjami po
  50 pozycji (płynne przewijanie przy 10 000 transakcji, patrz N-01).
* Wyszukiwanie po opisie, kategorii, kwocie („>100”, „12,50”) i sklepie z wynikami w ≤ 200 ms.
* Filtry: okres, typ, kategorie (wielokrotny wybór), konta, osoba w gospodarstwie, źródło
  (ręcznie / bank / paragon), „bez kategorii”. Aktywne filtry pokazywane są jako chipy
  z „×”, a „Wyczyść” usuwa wszystkie.
* Gesty (mobile): przesunięcie w lewo „Usuń”, w prawo „Zmień kategorię”. Każdy gest ma
  odpowiednik w menu kontekstowym (dostępność, N-07).

**F-09 Kategorie i reguły** · M · S-19, S-05
* Domyślnie 12 kategorii wydatków i 4 przychodów. Użytkownik może dodawać własne (nazwa,
  ikona z zestawu 120, kolor z palety `--cat-1..8`), ukrywać je i scalać.
* Reguła „Gdy opis zawiera *Biedronka*, ustaw *Jedzenie*” powstaje automatycznie po 2
  ręcznych zmianach kategorii dla tego samego sprzedawcy. Aplikacja pyta przy tym:
  „Zawsze przypisywać Biedronka do Jedzenie?”.

### Bank

**F-10 Połączenie z bankiem** · M · S-16 · FL-04
* Lista banków dostępnych przez agregatora PSD2 (patrz [07-architektura.md](07-architektura.md#integracje))
  z wyszukiwarką i logotypami. Na górze pokazujemy 8 najpopularniejszych banków w Polsce.
* Przed przekierowaniem do banku ekran wyjaśnia: jakie dane pobieramy (salda i historia),
  czego NIE robimy (nie wykonujemy przelewów, nie widzimy hasła), jak długo trwa zgoda (180 dni).
* Po powrocie z banku pierwszy import (do 12 miesięcy wstecz) działa w tle, a postęp
  widać na karcie konta.

**F-11 Import i deduplikacja** · M · S-04, S-15 · FL-04
* Synchronizacja: przy otwarciu aplikacji (jeśli ostatnia była ponad 1 h temu), co 6 h
  w tle i ręcznie gestem „pociągnij, aby odświeżyć”.
* Ręcznie dodana transakcja i późniejsza transakcja bankowa o tej samej kwocie, ±3 dni,
  na tym samym koncie, są łączone w jedną. Użytkownik widzi oznaczenie „Połączono z bankiem”
  i może połączenie cofnąć.
* Transakcje bankowe dostają kategorię z reguł (F-09) albo z modelu klasyfikacji
  (pewność ≥ 0,8), a w pozostałych przypadkach trafiają do „Do przejrzenia”.

**F-12 Odnowienie zgody** · M · S-15, S-18
* 7 dni i 1 dzień przed wygaśnięciem zgody użytkownik dostaje powiadomienie. Karta konta
  pokazuje „Zgoda wygasa za 7 dni · Odnów”.

### Budżety

**F-13 Budżety kategorii** · M · S-09, S-10 · FL-06
* Limit miesięczny dla każdej kategorii wydatków i opcjonalny limit całkowity.
* Stany: ✓ w normie (< próg), ! blisko limitu (≥ próg, domyślnie 80%), ✗ przekroczony
  (> 100%). Próg można zmienić w ustawieniach (50 do 100%).
* Opcja „Przenoś niewykorzystaną kwotę na kolejny miesiąc” (rollover), domyślnie wyłączona.

**F-14 Bezpieczna kwota dziennie** · M · S-03, S-09
* Pulpit pokazuje: „Możesz wydać jeszcze **1 240 zł**, ok. **95 zł dziennie** do 10.01”.
* Wzór: (suma limitów lub prognozowany przychód) - wydatki okresu - zaplanowane rachunki
  do końca okresu - planowane wpłaty na cele. Wynik dzielimy przez liczbę pozostałych dni.
* Po dotknięciu liczby otwiera się rozpisanie składników, czyli objaśnienie wzoru.

**F-15 Alerty budżetowe** · M · S-18 · FL-06
* Powiadomienie push przy przekroczeniu progu i 100%, najwyżej raz na kategorię i próg
  w okresie. W gospodarstwie dostają je osoby z rolą właściciel lub członek.

### Gospodarstwo

**F-16 Wspólne gospodarstwo** · M · S-17 · FL-05
* Właściciel zaprasza do 5 osób linkiem lub kodem QR (ważne 7 dni, jednorazowe).
* Role:
  * **Właściciel**: wszystko, łącznie z usunięciem gospodarstwa.
  * **Członek**: dodaje i edytuje transakcje oraz budżety.
  * **Obserwator**: tylko odczyt (np. nastolatek uczący się finansów).
* Każda transakcja pokazuje awatar autora. Filtr „Osoba” jest na liście transakcji.

**F-17 Prywatność w gospodarstwie** · M · S-15, S-17
* Każde konto ma przełącznik widoczności: „Wspólne” albo „Prywatne”. Transakcje z kont
  prywatnych nie są widoczne dla innych, a do wspólnych budżetów wliczają się tylko wtedy,
  gdy autor je udostępni.
* Opuszczenie gospodarstwa: dane prywatne zostają u autora, dane wspólne u gospodarstwa.

### Cele

**F-18 Cele oszczędnościowe** · M · S-11, S-12 · FL-07
* Cel ma nazwę, ikonę lub zdjęcie, kwotę docelową, termin (opcjonalny) i konto, na którym
  „leżą” pieniądze (opcjonalne).
* Prognoza: jeśli tempo wpłat z ostatnich 3 miesięcy nie wystarczy do terminu, cel dostaje
  status „zagrożony”, a aplikacja proponuje miesięczną kwotę („Odkładaj 420 zł/mies.,
  aby zdążyć”).
* Osiągnięcie celu: animacja świnki (wyłączona przy ograniczonym ruchu) i propozycja
  następnego celu.

**F-19 Automatyczne odkładanie** · C · S-12
* Reguły: zaokrąglanie wydatków do 5 zł, X% każdego wpływu, stała kwota co miesiąc.
  Reguły tylko *planują* kwotę, nie wykonują przelewów (PIS poza zakresem).

### Paragony

**F-20 Skan paragonu** · S · S-07, S-08 · FL-03
* Aparat z automatycznym wykrywaniem krawędzi i wyzwoleniem, gdy obraz jest ostry.
  Można też wybrać zdjęcie z galerii lub plik PDF (e-paragon).
* OCR odczytuje: sprzedawcę (NIP → nazwa), datę, sumę, walutę oraz opcjonalnie pozycje.
  Pola z pewnością < 0,9 są wyróżnione i wymagają potwierdzenia.
* Gdy istnieje transakcja bankowa o tej samej kwocie (±2 dni), paragon zostaje do niej
  dołączony i nie powstaje duplikat.

**F-21 Załączniki** · S · S-05
* Do 5 załączników na transakcję (JPG, PNG, PDF ≤ 10 MB). Zdjęcia są przechowywane
  zaszyfrowane, a miniatury generowane na serwerze.

### Rachunki

**F-22 Rachunki cykliczne** · M · S-13 · FL-08
* Rachunek ma nazwę, kwotę stałą lub szacowaną, częstotliwość (tydzień / miesiąc /
  kwartał / rok / własna), termin i konto.
* Przypomnienie N dni przed terminem (domyślnie 3) i w dniu terminu o 9:00.
* „Zapłacone” tworzy transakcję. Gdy przyjdzie pasująca transakcja bankowa, rachunek
  oznacza się sam.
* Widok kalendarza miesiąca z kropkami w dniach płatności i listą poniżej.

**F-23 Wykrywanie subskrypcji** · C · S-13
* Powtarzające się co miesiąc płatności do tego samego odbiorcy (≥ 3 razy) są proponowane
  jako rachunek: „Wygląda na subskrypcję: Spotify 23,99 zł/mies. Dodać?”.

### Analiza

**F-24 Raporty** · S · S-14
* Trend przychodów i wydatków (3 / 6 / 12 miesięcy), struktura wydatków (pierścień),
  porównanie z poprzednim okresem dla każdej kategorii (▲ / ▼ z procentem) oraz
  największe wydatki.
* Każdy wykres ma alternatywną tabelę danych („Pokaż jako tabelę”, N-07).

**F-25 Prognoza salda** · S · S-03, S-14
* Linia przewidywanego salda do końca okresu: obecne saldo + zaplanowane rachunki + średnie
  dzienne wydatki z 3 miesięcy. Pokazujemy pasmo niepewności. Gdy dane z mniej niż
  30 dni, prognozy nie pokazujemy.

**F-26 Eksport i import** · S · S-14, S-19
* Eksport CSV (separator `;`, kodowanie UTF-8 z BOM dla Excela) i PDF (raport miesięczny).
* Import CSV z mapowaniem kolumn i podglądem pierwszych 10 wierszy. Format zgodny
  z eksportem prototypu z zadań 1 i 2.

### Ogólne

**F-27 Tryb offline** · M · wszystkie · FL-10
* Dodawanie, edycja i przegląd danych z ostatnich 24 miesięcy działają bez sieci.
* Pasek „Offline · zmiany zostaną wysłane po połączeniu” informuje o braku sieci, a liczba
  oczekujących zmian jest widoczna w ustawieniach.
* Konflikty rozwiązywane są per pole: wygrywa późniejsza zmiana. Gdy obie strony zmieniły
  kwotę, użytkownik wybiera wersję.

**F-28 Wygląd i dostępność** · M · S-19
* Motywy: jasny, ciemny, systemowy, wysoki kontrast (zachowany z prototypu).
* Rozmiar tekstu zgodny z ustawieniem systemowym (Dynamic Type / skala czcionek), do 200%,
  bez obcinania treści.

**F-29 Powiadomienia** · M · S-18, S-19
* Centrum powiadomień w aplikacji (ostatnie 90 dni).
* Osobne przełączniki dla budżetów, rachunków, celów, banku, gospodarstwa i podsumowań.
  Godziny ciszy domyślnie 22:00 do 7:00.

**F-30 Prawa RODO** · M · S-19
* „Pobierz moje dane” (ZIP: JSON + CSV + załączniki, link ważny 7 dni).
* „Usuń konto”: dane usuwane po 14 dniach karencji (można anulować), kopie zapasowe
  po 35 dniach.

**F-31 Szybkie akcje systemowe** · C
* Widżet ekranu głównego („Zostało dziś: 95 zł” + „+”), skrót z ikony aplikacji
  (długie przytrzymanie: „Dodaj wydatek”, „Skanuj paragon”).

**F-32 Paleta poleceń i skróty (web)** · S · S-04
* `Ctrl+K` otwiera paletę poleceń z wyszukiwaniem po transakcjach, ekranach i akcjach.
  Skróty z prototypu zostają (lista w [04-nawigacja.md](04-nawigacja.md#skróty-klawiszowe-web)).

## 2.2 Wymagania niefunkcjonalne

| ID | Kategoria | Wymaganie | Sposób weryfikacji |
|---|---|---|---|
| N-01 | Wydajność | zimny start ≤ 2 s (średni telefon: Android 4 GB RAM), przejście między ekranami ≤ 300 ms, przewijanie 60 kl./s przy 10 000 transakcji | pomiar na urządzeniu referencyjnym, Android Macrobenchmark, Xcode Instruments |
| N-02 | Wydajność | odpowiedź API p95 ≤ 300 ms (bez wywołań do banku) | testy obciążeniowe k6: 500 żądań/s |
| N-03 | Dostępność | dostępność usługi ≥ 99,5% miesięcznie; aplikacja działa offline niezależnie od serwera | monitoring, SLO |
| N-04 | Bezpieczeństwo | TLS 1.3, szyfrowanie danych w spoczynku AES-256, tokeny bankowe w HSM/KMS, certificate pinning w aplikacjach mobilnych | przegląd architektury, test penetracyjny przed premierą |
| N-05 | Bezpieczeństwo | zgodność z OWASP ASVS poziom 2 i OWASP MASVS L2 | audyt zewnętrzny |
| N-06 | Prywatność | RODO: dane w UE (region eu-central), minimalizacja, rejestr czynności, DPIA dla danych bankowych; brak sprzedaży i profilowania reklamowego | dokumentacja IOD |
| N-07 | Dostępność cyfrowa | WCAG 2.1 AA: kontrast ≥ 4,5:1 (tekst) i 3:1 (UI), cele dotyku ≥ 48 × 48 px, pełna obsługa VoiceOver/TalkBack i klawiatury (web), alternatywa tabelaryczna dla wykresów, `prefers-reduced-motion` | audyt narzędziowy (axe, Accessibility Scanner) + test z użytkownikiem czytnika ekranu |
| N-08 | Lokalizacja | wszystkie teksty w plikach zasobów (ICU MessageFormat, poprawne formy liczby mnogiej: „1 transakcja, 2 transakcje, 5 transakcji”), format liczb i dat zgodny z ustawieniem (pl-PL: „1 234,56 zł”, „18.12.2026”) | przegląd zasobów, pseudolokalizacja (+40% długości) |
| N-09 | Platformy | iOS 16+, Android 9+ (API 28), przeglądarki: 2 ostatnie wersje Chrome, Firefox, Safari, Edge; szerokość web od 360 px | macierz urządzeń testowych |
| N-10 | Offline | lokalna baza szyfrowana (SQLCipher), kolejka zmian odporna na zamknięcie aplikacji, pełna synchronizacja ≤ 5 s dla 1 000 zmian | testy automatyczne trybu samolotowego |
| N-11 | Niezawodność | kopie zapasowe co 24 h, RPO ≤ 1 h (log WAL), RTO ≤ 4 h | test odtwarzania raz na kwartał |
| N-12 | Utrzymanie | pokrycie testami logiki ≥ 80%, architektura warstwowa (model / logika / widok) jak w prototypie, CI z testami UI na każdym PR | raport CI |
| N-13 | Obserwowalność | logi bez danych osobowych i kwot, crash reporting, analityka zdarzeń tylko za zgodą (opt-in) | przegląd planu analityki |
| N-14 | Zgodność | aplikacja nie jest instytucją płatniczą: korzysta z licencjonowanego agregatora AIS; regulamin i polityka prywatności zatwierdzone przez prawnika | dokumenty prawne |

## 2.3 Macierz śledzenia

| Wymaganie | Ekrany | Przepływy | Testy |
|---|---|---|---|
| F-01, F-02 | S-02, S-19 | FL-01 | T-01, T-02 |
| F-03 | S-01 | FL-01 | T-01 |
| F-04 | S-06, S-03 | FL-02 | T-03 |
| F-05 | S-05, S-04 | FL-09 | T-04 |
| F-06 | S-06, S-05 | FL-02 | T-05 |
| F-07 | S-05 | - | T-06 |
| F-08 | S-04 | - | T-07 |
| F-09 | S-05, S-19 | FL-04 | T-08 |
| F-10, F-11, F-12 | S-15, S-16, S-04 | FL-04 | T-09, T-10 |
| F-13, F-14, F-15 | S-03, S-09, S-10, S-18 | FL-06 | T-11, T-12 |
| F-16, F-17 | S-17, S-15 | FL-05 | T-13, T-14 |
| F-18, F-19 | S-11, S-12 | FL-07 | T-15 |
| F-20, F-21 | S-07, S-08, S-05 | FL-03 | T-16 |
| F-22, F-23 | S-13 | FL-08 | T-17 |
| F-24, F-25, F-26 | S-14, S-03 | - | T-18 |
| F-27 | wszystkie | FL-10 | T-19 |
| F-28, F-29, F-30 | S-18, S-19 | - | T-20, T-21 |
| F-31, F-32 | S-04 (web) | - | T-22 |
| N-07 | wszystkie | - | T-23 |
