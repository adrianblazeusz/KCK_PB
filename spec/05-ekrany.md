# 5. Specyfikacja ekranów

[← Spis treści](README.md)

Każda karta ekranu zawiera:
* **Cel**: na jakie pytanie użytkownika odpowiada ekran.
* **Elementy**: numeracja ① ② … odpowiada adnotacjom na wireframe'ach.
* **Stany**: pusty, ładowanie, błąd, offline.
* **Interakcje i walidację.**

Komponenty (`K-xx`) opisuje [06-style-guide.md](06-style-guide.md#komponenty).
Wireframe: [design/wireframes.html](design/wireframes.html), makieta: [design/prototyp.html](design/prototyp.html).

Wspólne zasady dla wszystkich ekranów:
* Ładowanie: szkielety (skeleton) w kształcie docelowej treści, nie spinner na cały ekran.
  Gdy ładowanie trwa ponad 10 s, pojawia się komunikat z przyciskiem „Spróbuj ponownie”.
* Offline: dane z lokalnej bazy, pasek „Offline” pod paskiem aplikacji (K-14).
* Błąd: komunikat mówi co się stało, czy dane są bezpieczne i co zrobić
  („Nie udało się pobrać kursów. Używamy wczorajszych. Spróbuj ponownie”).
* Odświeżanie częściowe: po zmianie danych aktualizowane są tylko dotknięte elementy
  (wiersz, pasek budżetu, karta salda), bez przeładowania ekranu i utraty pozycji
  przewinięcia. To zasada przeniesiona z prototypu (EventBus).

---

## S-01 Powitanie
**Cel:** w 10 sekund pokazać, co zyskam. · **Wymagania:** F-03 · **Flow:** FL-01

| Nr | Element | Opis |
|---|---|---|
| ① | Ilustracja | świnka z monetą (animacja 1,2 s, statyczna przy ograniczonym ruchu) |
| ② | Karuzela 3 kart | „Wydatki zapisują się same” / „Wspólny budżet z bliskimi” / „Zdążysz z celami”; kropki postępu, przesuwanie palcem lub strzałkami |
| ③ | Przycisk główny | „Zaczynamy” → S-02 rejestracja |
| ④ | Link | „Mam już konto” → S-02 logowanie |

Stany: brak danych. Offline: przycisk ③ aktywny, ale S-02 pokazuje „Potrzebne połączenie, by założyć konto”.

## S-02 Logowanie / rejestracja
**Cel:** wejść do aplikacji bezpiecznie i szybko. · **Wymagania:** F-01, F-02 · **Flow:** FL-01

| Nr | Element | Opis |
|---|---|---|
| ① | Przyciski dostawców | „Kontynuuj z Apple” / „Kontynuuj z Google” (zgodnie z wytycznymi marek) |
| ② | Separator | „lub e-mailem” |
| ③ | Pole e-mail | `type=email`, autouzupełnianie systemowe |
| ④ | Pole hasło | pokaż/ukryj (ikona oka z etykietą), miernik siły przy rejestracji |
| ⑤ | Przycisk główny | „Załóż konto” / „Zaloguj się” |
| ⑥ | Linki | „Nie pamiętam hasła”, przełącznik logowanie / rejestracja, regulamin i polityka prywatności |

Walidacja: pola sprawdzane po opuszczeniu (blur), nie w trakcie pisania. Komunikaty
pojawiają się pod polem, a fokus przechodzi na pierwsze błędne pole.
* E-mail: „Wpisz adres w formacie nazwa@domena.pl”.
* Hasło: „Hasło musi mieć co najmniej 10 znaków” albo „To hasło wyciekło w innych
  serwisach, wybierz inne”.

Stany: ładowanie (przycisk ⑤ ze spinnerem, pola zablokowane), blokada po 5 próbach.

## S-03 Pulpit
**Cel:** „Ile mogę jeszcze wydać i czy wszystko w porządku?” · **Wymagania:** F-13, F-14, F-22, F-25 · **Flow:** FL-02, FL-06

| Nr | Element | Opis |
|---|---|---|
| ① | Przełącznik okresu | „‹ Grudzień 2026 ›”, dotknięcie nazwy = wybór miesiąca, „Wróć do bieżącego” gdy inny |
| ② | Karta „Bezpieczna kwota” (K-04 hero) | „Możesz jeszcze wydać 1 240 zł · ok. 95 zł dziennie do 10.01”; pasek postępu okresu; dotknięcie = rozpisanie wzoru (F-14) |
| ③ | Karty kont (przewijane poziomo) | nazwa, saldo, logo banku, czas synchronizacji „2 min temu” |
| ④ | Sekcja „Wymaga uwagi” | maks. 3 pozycje: przekroczone budżety, rachunki ≤ 3 dni, transakcje do przejrzenia, wygasające zgody; każda z akcją |
| ⑤ | Mini-wykres | wydatki dzień po dniu + linia prognozy (F-25); dotknięcie = S-14 |
| ⑥ | Ostatnie transakcje | 5 pozycji (K-07), „Zobacz wszystkie” → S-04 |
| ⑦ | Cele | 2 najbliższe cele z paskiem postępu → S-12 |
| ⑧ | FAB „+” | S-06; przytrzymanie: menu dodawania |

Stany:
* **Pusty** (nowe konto): ② pokazuje „Dodaj pierwszy wydatek albo połącz bank” z dwoma
  przyciskami, a ③ do ⑦ są ukryte.
* **Brak budżetów:** ② pokazuje saldo okresu i link „Ustaw budżety, aby widzieć,
  ile możesz wydać”.
* **Offline:** dane lokalne, przy kartach kont napis „ostatnia synchronizacja 14:20”.

## S-04 Transakcje
**Cel:** znaleźć i uporządkować transakcje. · **Wymagania:** F-05, F-08, F-11, F-32

| Nr | Element | Opis |
|---|---|---|
| ① | Pole wyszukiwania | podpowiedzi składni („>100”, „konto:gotówka”), wyniki na żywo |
| ② | Chipy filtrów | okres, typ, kategorie, konta, osoba, źródło; „Filtry” otwiera arkusz z pełną listą |
| ③ | Pasek podsumowania | „24 transakcje · wydatki 3 559,25 zł · przychody 6 200,00 zł” (liczba mnoga wg N-08) |
| ④ | Sekcja „Do przejrzenia (18)” | zwijana, transakcje bankowe bez pewnej kategorii, szybki wybór kategorii z chipów |
| ⑤ | Lista pogrupowana po dniach | nagłówek dnia: „Pon., 15 grudnia · -373,98 zł”, wiersze K-07 |
| ⑥ | Wiersz K-07 | ikona kategorii, opis, kategoria · konto · awatar autora, kwota ze znakiem i strzałką, znacznik źródła (🏦 bank, 🧾 paragon, ↻ cykliczna) |

Web: lista jest tabelą z sortowaniem po kolumnach, a szczegóły otwierają się w panelu
bocznym. Zaznaczanie wielu wierszy (`Shift`, `Ctrl`) pozwala zmienić kategorię lub usunąć
wiele naraz.

Stany:
* **Brak wyników wyszukiwania:** „Nic nie znaleziono dla «biedrona». Sprawdź pisownię
  lub wyczyść filtry” z przyciskiem „Wyczyść filtry”.
* **Pusty okres:** „Brak transakcji w listopadzie” z przyciskiem „Dodaj”.

## S-05 Szczegóły transakcji
**Cel:** zobaczyć i poprawić jedną transakcję. · **Wymagania:** F-05, F-06, F-07, F-09, F-21

| Nr | Element | Opis |
|---|---|---|
| ① | Nagłówek | kwota duża (K-04), typ ▲/▼, kwota bazowa i kurs, jeśli inna waluta |
| ② | Pola | kategoria, konto, data, opis, sprzedawca, autor (gospodarstwo), notatka |
| ③ | Podział | „Podziel na kategorie” → lista części z sumą kontrolną (F-07) |
| ④ | Załączniki | miniatury paragonów, „Dodaj zdjęcie” |
| ⑤ | Źródło | „Zaimportowano z mBank 15.12, 18:02” / „Dodano ręcznie przez Kasię”; dla połączonych: „Połączono z wpisem ręcznym · Rozłącz” |
| ⑥ | Akcje | Usuń / Ukryj (bank), Duplikuj, „Zawsze kategoryzuj tak sprzedawcę” |

Edycja odbywa się w miejscu. Każde pole zapisuje się po zmianie i pokazuje snackbar
z „Cofnij”, więc nie ma osobnego trybu edycji ani przycisku „Zapisz”.
Walidacja jak w S-06.

## S-06 Szybkie dodawanie (arkusz)
**Cel:** zapisać wydatek w ≤ 5 s. · **Wymagania:** F-04, F-06 · **Flow:** FL-02

| Nr | Element | Opis |
|---|---|---|
| ① | Przełącznik typu (K-09 segmented) | ▼ Wydatek / ▲ Przychód / ⇄ Przelew; `Ctrl+T` na web |
| ② | Pole kwoty | duża czcionka (`--text-display`), waluta obok jako przycisk (lista z wyszukiwaniem, ostatnio używane na górze) |
| ③ | Chipy kategorii | 5 podpowiedzi + „Więcej” (siatka wszystkich kategorii) |
| ④ | Wiersz szczegółów | data („Dziś”, chip „Wczoraj”, kalendarz), konto, opis z podpowiedziami z historii |
| ⑤ | „Więcej opcji” | powtarzanie (tworzy rachunek F-22), załącznik, podział |
| ⑥ | Podgląd | „▼ 12,50 zł · Jedzenie · Gotówka · dziś” (jak w prototypie GUI) |
| ⑦ | Przycisk „Zapisz” | pełna szerokość nad klawiaturą |

Walidacja (komunikaty pod polem, kolor błędu + ikona ✗):

| Pole | Reguła | Komunikat |
|---|---|---|
| Kwota | wymagana, > 0, ≤ 9 999 999,99, maks. 2 miejsca po przecinku | „Wpisz kwotę większą od zera, np. 12,50” |
| Data | nie później niż +1 rok, nie wcześniej niż 2000-01-01 | „Data musi być między 01.01.2000 a 18.12.2027” |
| Opis | ≤ 120 znaków (licznik od 100) | „Opis może mieć maksymalnie 120 znaków” |
| Waluta | kurs dostępny | brak kursu offline: „Brak kursu EUR z dziś. Użyjemy kursu z 17.12” (ostrzeżenie, nie blokuje) |

## S-07 Skaner paragonu
**Cel:** zrobić czytelne zdjęcie bez wysiłku. · **Wymagania:** F-20 · **Flow:** FL-03

| Nr | Element | Opis |
|---|---|---|
| ① | Podgląd aparatu | ramka wykrytego paragonu (kolor primary, pulsuje przy wykryciu) |
| ② | Wskazówka | „Zmieść cały paragon w kadrze” / „Trzymaj nieruchomo…” / „Za ciemno, włącz latarkę” |
| ③ | Przyciski | latarka, wyzwalacz (ręczny), galeria / plik, tryb „Długi paragon” (zdjęcia sklejane) |
| ④ | Zamknij | „×” w lewym górnym rogu |

Dostępność: wskazówki ② są ogłaszane przez czytnik ekranu, a przy wykryciu ostrego obrazu
telefon wibruje.

## S-08 Weryfikacja paragonu
**Cel:** potwierdzić odczytane dane. · **Wymagania:** F-20, F-21

| Nr | Element | Opis |
|---|---|---|
| ① | Miniatura | powiększenie po dotknięciu; dotknięcie pola ② podświetla miejsce na zdjęciu |
| ② | Pola odczytane | sprzedawca, data, suma, waluta; niepewne mają tło `--color-warning-soft` i ikonę ! z etykietą „Sprawdź” |
| ③ | Pozycje (opcjonalnie) | lista produktów z cenami, możliwość przypisania innej kategorii do pozycji (podział F-07) |
| ④ | Dopasowanie | karta „Pasuje do transakcji z banku: Biedronka -56,14 zł, 15.12 · Dołącz” |
| ⑤ | Akcje | „Zapisz wydatek” / „Dołącz do transakcji”, „Zrób zdjęcie ponownie” |

## S-09 Budżety
**Cel:** „W której kategorii muszę uważać?” · **Wymagania:** F-13, F-14 · **Flow:** FL-06

| Nr | Element | Opis |
|---|---|---|
| ① | Podsumowanie | „Wydano 1 759 zł z 2 500 zł (70%) · ✗ przekroczone: 2” + bezpieczna kwota dziennie |
| ② | Lista pasków (K-08) | ikona, nazwa, pasek, „615 / 1 000 zł · zostało 385 zł”, status ze znakiem ✓ ! ✗; sortowanie: najpierw przekroczone, potem blisko, potem alfabetycznie |
| ③ | Bez limitu | zwinięta sekcja „Kategorie bez limitu (4)” z wydaną kwotą i „Ustaw limit” |
| ④ | Akcje | „Kopiuj limity z poprzedniego miesiąca”, „Zaproponuj limity” (średnia z 3 mies.) |

Dotknięcie paska otwiera S-10. Przytrzymanie paska otwiera listę transakcji tej kategorii.

## S-10 Edycja limitu (arkusz)
**Cel:** ustawić limit bez liczenia w głowie. · **Wymagania:** F-13

Pole kwoty, a pod nim kontekst: „Średnio wydajesz 980 zł/mies. (ostatnie 3 mies.)” i chipy
szybkiego wyboru („900”, „1 000”, „1 200”). Dostępne są też przełącznik „Przenoś
niewykorzystaną kwotę” i akcja „Usuń limit”.
Walidacja: limit > 0 i ≤ 9 999 999,99. Komunikat: „Limit musi być większy od zera”.

## S-11 Cele
**Cel:** „Jak idą moje oszczędności?” · **Wymagania:** F-18

Karty celów (K-10): ikona lub zdjęcie, nazwa, „2 400 / 6 000 zł”, pierścień postępu,
status (✓ na dobrej drodze / ! zagrożony / termin minął) oraz termin.
Przycisk „Nowy cel” jest na górze listy i w stanie pustym („Na co oszczędzasz? Wakacje,
laptop, poduszka finansowa…”). Zakładki pokazują „Aktywne” i „Osiągnięte”.

## S-12 Szczegóły celu
**Cel:** wpłacić i zobaczyć prognozę. · **Wymagania:** F-18, F-19 · **Flow:** FL-07

Duży pierścień postępu z kwotą i prognoza słowami: „W tym tempie osiągniesz cel w sierpniu
2027, 2 miesiące po terminie”. Pod spodem:
* wykres wpłat w czasie z linią „potrzebne tempo”,
* przyciski „Wpłać” i „Wypłać”,
* historia wpłat,
* reguły automatycznego odkładania (F-19),
* edycja i archiwizacja.

## S-13 Rachunki
**Cel:** „Co i kiedy muszę zapłacić?” · **Wymagania:** F-22, F-23 · **Flow:** FL-08

| Nr | Element | Opis |
|---|---|---|
| ① | Podsumowanie | „Do końca okresu: 4 rachunki, 2 140 zł” |
| ② | Kalendarz miesiąca | kropki w dniach płatności (kolor statusu + kształt: ● do zapłaty, ✓ zapłacony, ! po terminie) |
| ③ | Lista | najbliższe najpierw, przycisk „Zapłacone” w wierszu |
| ④ | Propozycje | „Wygląda na subskrypcję: Spotify 23,99 zł/mies. · Dodaj / Ignoruj” (F-23) |

## S-14 Raporty
**Cel:** zrozumieć, dokąd idą pieniądze. · **Wymagania:** F-24, F-25, F-26

Elementy:
* zakres (3 / 6 / 12 mies. / własny),
* wykres trendu słupkowy,
* pierścień struktury wydatków z legendą procentową,
* tabela porównania z poprzednim okresem: „Jedzenie 615 zł ▲ 12%”,
* prognoza salda,
* top 5 wydatków,
* przyciski „Eksportuj CSV” i „Raport PDF”.

Każdy wykres ma przełącznik „Wykres / Tabela” (N-07). Dotknięcie słupka lub wycinka
pokazuje szczegóły i link do przefiltrowanej listy S-04.

## S-15 Konta
**Cel:** zarządzać źródłami pieniędzy. · **Wymagania:** F-10, F-11, F-12, F-17

Grupy: „Banki” (karta K-11: logo, nazwa, saldo, stan zgody, ostatnia synchronizacja,
przełącznik Wspólne / Prywatne), „Gotówka i karty” (konta ręczne z saldem początkowym)
oraz „Razem: 15 749,96 zł”.
Akcje: „Połącz bank” (S-16), „Dodaj konto ręczne”, a na karcie: Synchronizuj, Odnów zgodę,
Rozłącz (z potwierdzeniem: „Historia zostanie, nowe transakcje przestaną się pobierać”).
Stan błędu synchronizacji: karta ma ramkę warning i tekst „Nie udało się pobrać danych
z banku 2 h temu · Spróbuj ponownie”.

## S-16 Połączenie z bankiem (kreator 3 kroki)
**Cel:** połączyć bank bez obaw. · **Wymagania:** F-10 · **Flow:** FL-04

Wskaźnik kroków „1 Bank · 2 Zgoda · 3 Konta”.
1. Wyszukiwarka i siatka logotypów banków.
2. Wyjaśnienie zgody: ikony z opisem „Widzimy: salda, historię”, „Nie widzimy: hasła,
   nie robimy przelewów”, „Zgoda na 180 dni, odwołasz ją w każdej chwili”. Przycisk
   „Przejdź do [bank]”.
3. Lista kont z checkboxami, wybór widoczności i nazwy.

Stan ładowania: po powrocie z banku ekran pokazuje „Łączymy się z bankiem…” z animacją
monety. Po 30 s pojawia się „To trwa dłużej niż zwykle. Możesz zamknąć ten ekran,
damy znać.”

## S-17 Gospodarstwo
**Cel:** dzielić budżet z bliskimi. · **Wymagania:** F-16, F-17 · **Flow:** FL-05

Lista członków (awatar, imię, rola, „dołączyła 12.11”), przycisk „Zaproś osobę” (arkusz
z wyborem roli, linkiem do skopiowania, kodem QR, udostępnianiem systemowym) oraz
oczekujące zaproszenia z „Anuluj”.
Sekcje „Co jest wspólne” (konta, budżety, cele) i „Twoje prywatne konta”.
Właściciel ma „Usuń gospodarstwo”, pozostali „Opuść gospodarstwo”.

## S-18 Powiadomienia
**Cel:** nic ważnego nie umknie. · **Wymagania:** F-12, F-15, F-29

Lista powiadomień pogrupowana na „Dziś”, „Wcześniej w tym tygodniu” i „Starsze”. Każde ma
ikonę typu, treść, czas i akcję główną. Nieprzeczytane mają kropkę i pogrubiony tytuł.
Akcje: „Oznacz wszystkie jako przeczytane” i link do ustawień powiadomień.

## S-19 Ustawienia
**Cel:** dopasować aplikację. · **Wymagania:** F-02, F-09, F-26, F-28, F-29, F-30

Sekcje (lista z grupami, jak w ustawieniach systemowych):
* **Profil:** imię, e-mail, zdjęcie, plan (Darmowy / Plus).
* **Bezpieczeństwo:** blokada aplikacji, czas blokady, biometria, 2FA, aktywne urządzenia
  (wylogowanie zdalne).
* **Finanse:** waluta główna, dzień startu okresu, próg ostrzeżenia budżetu, kategorie
  i reguły.
* **Wygląd:** motyw (Jasny / Ciemny / Systemowy / Wysoki kontrast), podgląd na żywo,
  ograniczenie animacji, „Ukrywaj kwoty na pulpicie” (tryb dyskretny).
* **Powiadomienia:** przełączniki per typ, godziny ciszy.
* **Dane:** eksport, import, kosz (30 dni), „Pobierz moje dane”, „Usuń konto”
  (czerwony, z potwierdzeniem przez wpisanie słowa USUŃ).
* **Pomoc:** centrum pomocy, kontakt, wersja, licencje.

Każda zmiana zapisuje się od razu (jak w prototypie) i obowiązuje na wszystkich
urządzeniach użytkownika.

## S-20 Więcej (mobile)
**Cel:** dostęp do rzadziej używanych sekcji. Lista: Rachunki, Raporty, Konta,
Gospodarstwo, Powiadomienia, Ustawienia, Pomoc. Każda pozycja ma ikonę i krótki opis,
a „Rachunki” ma licznik pozycji wymagających uwagi.
