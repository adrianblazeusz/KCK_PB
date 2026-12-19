# Skarbonka Plus: specyfikacja aplikacji (zadanie 3, KCK)

Specyfikacja zaawansowanej, wieloplatformowej wersji aplikacji **Skarbonka**:
iOS, Android i przeglądarka. Jest przeznaczona do przekazania zewnętrznemu zespołowi
wykonawczemu i ma wystarczyć do implementacji bez dodatkowych ustaleń. Kwestie
otwarte zebrano w [08-wdrozenie.md](08-wdrozenie.md#kwestie-otwarte).

Aplikacja z zadań 1 i 2 (tryb tekstowy i graficzny, katalog `skarbonka/`) jest
**działającym prototypem** logiki: modelu danych, budżetów, statystyk, walut NBP,
cofania i częściowego odświeżania. Skarbonka Plus rozwija ją o synchronizację z bankiem,
wspólne budżety, cele oszczędnościowe, skanowanie paragonów, przypomnienia o rachunkach
i prognozy.

## Spis treści

| Nr | Dokument | Zawartość |
|---|---|---|
| 1 | [Wizja produktu](01-wizja.md) | problem, cele, persony, zakres, metryki sukcesu |
| 2 | [Wymagania](02-wymagania.md) | wymagania funkcjonalne (historyjki + kryteria akceptacji), niefunkcjonalne |
| 3 | [Diagramy flow](03-flow.md) | przepływy użytkownika, w tym ścieżki błędów |
| 4 | [Nawigacja](04-nawigacja.md) | mapa ekranów, wzorce nawigacji mobile/web, deep linki, skróty |
| 5 | [Ekrany](05-ekrany.md) | karta każdego ekranu: elementy, stany, interakcje, walidacja |
| 6 | [Style guide](06-style-guide.md) | kolory, typografia, siatka, komponenty, ruch, ton komunikatów |
| 7 | [Architektura i API](07-architektura.md) | model danych, architektura, kontrakt REST, integracje, bezpieczeństwo |
| 8 | [Wdrożenie i odbiór](08-wdrozenie.md) | etapy, testy akceptacyjne, kryteria odbioru, ryzyka |

Materiały wizualne (otwórz w przeglądarce):

| Plik | Zawartość |
|---|---|
| [design/wireframes.html](design/wireframes.html) | wireframes lo-fi wszystkich ekranów, z numerowanymi adnotacjami |
| [design/style-guide.html](design/style-guide.html) | wizualny style guide: paleta, typografia, komponenty w stanach |
| [design/prototyp.html](design/prototyp.html) | **pełny design**: klikalny prototyp hi-fi (mobile i web, jasny i ciemny) |
| [design/tokens.css](design/tokens.css) | tokeny projektowe: jedno źródło wartości dla wszystkich platform |
| `design/png/` | zrzuty makiet do wydruku / prezentacji |

## Jak czytać specyfikację

* **Identyfikatory** łączą dokumenty w macierz śledzenia:
  * `F-xx`: wymaganie funkcjonalne,
  * `N-xx`: wymaganie niefunkcjonalne,
  * `FL-xx`: diagram przepływu,
  * `S-xx`: ekran,
  * `K-xx`: komponent,
  * `T-xx`: test akceptacyjny.

  Każde wymaganie wskazuje ekrany i przepływy, które je realizują, a każdy ekran wskazuje
  wymagania. Pełna macierz jest w [02-wymagania.md](02-wymagania.md#macierz-śledzenia).
* **Priorytety** według MoSCoW:
  * **M** (must): wymagane w wersji 1.0,
  * **S** (should): wersja 1.0, jeśli pozwoli czas,
  * **C** (could): wersja 1.x,
  * **W** (won't): świadomie poza zakresem.
* Diagramy zapisano w **Mermaid**. GitHub, GitLab i VS Code renderują je bezpośrednio.
* Wartości wizualne (kolory, odstępy, czcionki) pochodzą **wyłącznie** z `design/tokens.css`.
  Liczby w makietach są ilustracją, a w razie rozbieżności rozstrzygają tokeny.
* Język interfejsu: polski (wersja 1.0), angielski (wersja 1.1). Wszystkie teksty UI
  w specyfikacji są docelowymi treściami, nie zastępczym tekstem.

## Słownik pojęć

| Pojęcie | Znaczenie |
|---|---|
| Transakcja | pojedynczy przychód lub wydatek: kwota, waluta, data, kategoria, konto, opis |
| Konto | źródło pieniędzy: konto bankowe (synchronizowane lub ręczne), gotówka, karta |
| Okres rozliczeniowy | miesiąc liczony od wybranego dnia (np. od dnia wypłaty, 10.) |
| Budżet | miesięczny limit wydatków w kategorii; progi: w normie, blisko limitu, przekroczony |
| Gospodarstwo | wspólna przestrzeń kilku użytkowników (rodzina, para, współlokatorzy) |
| Cel | kwota do odłożenia do określonej daty (np. „Wakacje 2027: 6 000 zł do 30.06”) |
| Rachunek | cykliczna płatność z terminem (czynsz, prąd, abonament) i przypomnieniem |
| Synchronizacja bankowa | pobieranie historii konta przez API PSD2 (AIS) za zgodą użytkownika |
| Paragon | zdjęcie dowodu zakupu, z którego OCR odczytuje sklep, datę, kwotę i pozycje |
| Kwota bazowa | kwota przeliczona na walutę główną użytkownika po kursie NBP z dnia transakcji |
