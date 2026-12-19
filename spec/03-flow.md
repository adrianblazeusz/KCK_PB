# 3. Diagramy flow (przepływy użytkownika)

[← Spis treści](README.md)

Legenda kształtów:

| Kształt | Znaczenie |
|---|---|
| `([...])` | start lub koniec przepływu |
| `[...]` | ekran albo krok widoczny dla użytkownika (z numerem `S-xx`) |
| `{...}` | decyzja użytkownika lub systemu |
| `[[...]]` | działanie systemu w tle (serwer, synchronizacja) |
| `>...]` | komunikat: snackbar, powiadomienie, dialog |

Ścieżki błędów oznaczono czerwonym kolorem (`classDef err`), a ścieżkę „szczęśliwą” pogrubionymi strzałkami.

---

## FL-01 Pierwsze uruchomienie i onboarding (F-01, F-03)

```mermaid
flowchart TD
    A([Instalacja i pierwsze otwarcie]) --> B["S-01 Ekran powitalny<br/>3 karty korzyści"]
    B -->|Zaczynamy| C["S-02 Rejestracja"]
    B -->|Mam już konto| L["S-02 Logowanie"]
    C --> D{"Metoda"}
    D -->|E-mail + hasło| E{"Hasło poprawne?<br/>min. 10 znaków, nie z wycieku"}
    E -->|Nie| E1>"Błąd przy polu:<br/>Hasło jest zbyt popularne"]:::err --> C
    E -->|Tak| F[["Utworzenie konta,<br/>wysłanie linku weryfikacyjnego"]]
    D -->|Apple / Google| F
    L --> G{"Dane poprawne?"}
    G -->|Nie, < 5 prób| G1>"Nieprawidłowy e-mail lub hasło"]:::err --> L
    G -->|Nie, 5. próba| G2>"Logowanie zablokowane do 14:35"]:::err
    G -->|Tak, nowe urządzenie| H["Kod 2FA / passkey"]
    G -->|Tak| P
    H --> P
    F ==> O1["Krok 1/4: Waluta główna<br/>domyślnie PLN"]
    O1 ==> O2["Krok 2/4: Od którego dnia liczysz miesiąc?<br/>np. dzień wypłaty"]
    O2 ==> O3{"Krok 3/4: Skąd wziąć dane?"}
    O3 -->|Połącz bank| FL04[["FL-04 Połączenie z bankiem"]]
    O3 -->|Import CSV| IMP["Import z mapowaniem kolumn"]
    O3 -->|Zacznę ręcznie| O4
    FL04 --> O4["Krok 4/4: Propozycja budżetów<br/>średnia z 3 mies. lub szablon"]
    IMP --> O4
    O4 -->|Akceptuj / Pomiń| P(["S-03 Pulpit + podpowiedź: Dodaj pierwszy wydatek"])
    classDef err fill:#FCE6E9,stroke:#C62839,color:#1E2230
```

## FL-02 Szybkie dodanie wydatku, także offline (F-04, F-06, F-27)

```mermaid
flowchart TD
    A([Dowolny ekran z przyciskiem +]) ==> B["S-06 Arkusz szybkiego dodawania<br/>fokus w polu kwoty"]
    B ==> C["Wpisanie kwoty"]
    C --> D{"Kwota poprawna?<br/>0,01 do 9 999 999,99"}
    D -->|Nie| D1>"Pod polem: Wpisz kwotę, np. 12,50<br/>Zapisz nieaktywny"]:::err --> C
    D ==>|Tak| E{"Podpowiedziana kategoria trafna?"}
    E ==>|Tak| G
    E -->|Nie| F["Wybór z chipów lub Więcej kategorii"] --> G
    G{"Inne pola do zmiany?<br/>waluta, data, konto, opis"} -->|Tak| H["Rozwinięcie: Więcej szczegółów"] --> I
    G ==>|Nie| I["Zapisz"]
    I --> J{"Jest połączenie?"}
    J ==>|Tak| K[["Zapis lokalny + wysłanie na serwer"]]
    J -->|Nie| K2[["Zapis lokalny + kolejka zmian"]]
    K2 --> K3>"Pasek: Offline, zmiany zostaną wysłane"]
    K ==> M>"Snackbar: Dodano 12,50 zł · Jedzenie [Cofnij]"]
    K3 --> M
    M -->|Cofnij w ciągu 10 s| N[["Usunięcie transakcji"]] --> Z
    M ==> Q{"Przekroczony próg budżetu?"}
    Q -->|Tak| FL06[["FL-06 Alert budżetowy"]] --> Z
    Q ==>|Nie| Z([Powrót na poprzedni ekran, zaktualizowany tylko zmieniony fragment])
    classDef err fill:#FCE6E9,stroke:#C62839,color:#1E2230
```

## FL-03 Skanowanie paragonu (F-20, F-21)

```mermaid
flowchart TD
    A([Przytrzymanie + lub Skanuj paragon]) --> P{"Zgoda na aparat?"}
    P -->|Nie pytano| P1>"Dialog systemowy"] --> P
    P -->|Odmowa| P2["Ekran: Aparat jest wyłączony<br/>Otwórz ustawienia lub Wybierz z galerii"]:::err
    P2 --> G["Wybór zdjęcia / PDF"]
    P ==>|Tak| B["S-07 Podgląd aparatu<br/>ramka wykrywania krawędzi"]
    B ==>|Obraz ostry: auto| C[["Kadrowanie, prostowanie, kompresja"]]
    B -->|Ręczne zdjęcie| C
    G --> C
    C ==> D[["OCR na serwerze ≤ 4 s"]]
    D --> E{"Wynik"}
    E -->|Brak sieci| E1>"Paragon zapisany, odczytamy go po połączeniu"]:::err --> Z2([Szkic w Do przejrzenia])
    E -->|Nieczytelny| E2>"Nie udało się odczytać. Zrób zdjęcie bliżej, przy lepszym świetle"]:::err --> B
    E ==>|Odczytano| F["S-08 Weryfikacja<br/>niepewne pola wyróżnione"]
    F --> H{"Jest pasująca transakcja bankowa?<br/>kwota, ±2 dni"}
    H -->|Tak| I["Propozycja: Dołącz do transakcji z 15.12 Biedronka -56,14 zł"]
    H ==>|Nie| J["Zapisz jako nowy wydatek"]
    I --> K[["Załącznik dołączony, brak duplikatu"]]
    J ==> K2[["Nowa transakcja + załącznik"]]
    K --> Z([Snackbar + powrót])
    K2 ==> Z
    classDef err fill:#FCE6E9,stroke:#C62839,color:#1E2230
```

## FL-04 Połączenie z bankiem (F-10, F-11, F-12)

```mermaid
flowchart TD
    A([Konta → Połącz bank<br/>lub krok 3 onboardingu]) ==> B["S-16 krok 1: Wybór banku<br/>wyszukiwarka + popularne"]
    B ==> C["S-16 krok 2: Co udostępniasz?<br/>salda i historia, 180 dni, bez przelewów"]
    C -->|Anuluj| Z0([Powrót bez zmian])
    C ==>|Przejdź do banku| D[["Przekierowanie do bankowości<br/>agregator PSD2"]]
    D --> E{"Wynik autoryzacji"}
    E -->|Anulowano w banku| E1>"Nie połączono. Możesz spróbować ponownie w każdej chwili"]:::err --> B
    E -->|Błąd banku / timeout| E2>"Bank chwilowo nie odpowiada. Spróbujemy ponownie automatycznie"]:::err --> Z0
    E ==>|Zgoda udzielona| F["S-16 krok 3: Wybór kont do importu<br/>+ widoczność Wspólne / Prywatne"]
    F ==> G[["Import historii do 12 mies. w tle"]]
    G ==> H[["Kategoryzacja: reguły → model → Do przejrzenia"]]
    H ==> I[["Deduplikacja z ręcznymi wpisami"]]
    I ==> J>"Powiadomienie: Zaimportowano 342 transakcje, 18 do przejrzenia"]
    J ==> Z([S-15 Konta: karta banku z saldem])
    Z -.->|173. dzień zgody| R>"Zgoda wygasa za 7 dni · Odnów"]
    R -.-> D
    classDef err fill:#FCE6E9,stroke:#C62839,color:#1E2230
```

## FL-05 Zaproszenie do gospodarstwa (F-16, F-17)

```mermaid
sequenceDiagram
    autonumber
    actor M as Marek (właściciel)
    participant App as Aplikacja Marka
    participant API as Serwer
    actor K as Kasia
    participant App2 as Aplikacja Kasi
    M->>App: S-17 Gospodarstwo → Zaproś osobę
    App->>M: wybór roli (Członek / Obserwator)
    App->>API: POST /households/{id}/invites
    API-->>App: link + kod QR (7 dni, jednorazowy)
    M->>K: wysyła link (komunikator) lub pokazuje QR
    K->>App2: otwiera link
    alt Kasia nie ma aplikacji
        App2->>K: sklep z aplikacją, po instalacji link otwiera się ponownie (deferred deep link)
    end
    App2->>K: „Marek zaprasza Cię do gospodarstwa Dom jako Członek”
    alt Akceptuje
        App2->>API: POST /invites/{token}/accept
        API-->>App2: dostęp do wspólnych kont, budżetów, celów
        App2->>K: wybór, które własne konta udostępnić (domyślnie: żadne)
        API--)App: powiadomienie „Kasia dołączyła”
    else Link wygasł lub użyty
        API-->>App2: 410 Gone
        App2->>K: „Zaproszenie wygasło. Poproś Marka o nowe.”
    else Odrzuca
        App2->>API: POST /invites/{token}/decline
        API--)App: „Kasia odrzuciła zaproszenie”
    end
```

## FL-06 Alert budżetowy (F-13, F-15) i stany paska budżetu

```mermaid
stateDiagram-v2
    [*] --> W_normie: nowy okres
    W_normie --> Blisko_limitu: wydatki ≥ próg (80%)
    Blisko_limitu --> Przekroczony: wydatki > 100%
    W_normie --> Przekroczony: jeden duży wydatek
    Blisko_limitu --> W_normie: usunięcie / zmiana limitu
    Przekroczony --> Blisko_limitu: usunięcie / zmiana limitu
    Przekroczony --> W_normie: podniesienie limitu
    W_normie --> [*]: koniec okresu (rollover opcjonalny)
    Blisko_limitu --> [*]
    Przekroczony --> [*]

    note right of Blisko_limitu
        Push raz na okres:
        „Jedzenie: wydano 82% limitu.
        Zostało 180 zł na 9 dni”
        Pasek ! w kolorze warning
    end note
    note right of Przekroczony
        Push raz na okres:
        „Przekroczono budżet Rachunki o 15,61 zł”
        Akcje: Zobacz / Podnieś limit
        Pasek ✗ w kolorze expense
    end note
```

## FL-07 Cel oszczędnościowy (F-18, F-19)

```mermaid
flowchart TD
    A([S-11 Cele → Nowy cel]) ==> B["Nazwa + ikona lub zdjęcie"]
    B ==> C["Kwota docelowa"]
    C ==> D{"Termin?"}
    D ==>|Tak| E[["Wyliczenie: potrzebne X zł/mies."]]
    D -->|Bez terminu| F
    E ==> F["Podsumowanie i Utwórz"]
    F ==> G(["S-12 Szczegóły celu"])
    G --> H["Wpłać / Wypłać"]
    H --> I[["Aktualizacja postępu i prognozy"]]
    I --> J{"Status"}
    J -->|Tempo wystarcza| K["✓ Na dobrej drodze"]
    J -->|Za wolno| L>"! Zagrożony: odkładaj 420 zł/mies., aby zdążyć do 30.06"]
    L --> L1{"Akcja"}
    L1 -->|Zmień termin| B
    L1 -->|Ustaw automatyczne odkładanie| M["Reguła F-19"]
    J ==>|100%| N>"Animacja: świnka pełna! Cel osiągnięty"]
    N ==> O{"Co dalej?"}
    O -->|Nowy cel| A
    O -->|Archiwizuj| P([Cel w archiwum])
```

## FL-08 Przypomnienie o rachunku (F-22)

```mermaid
flowchart LR
    A[["Harmonogram:<br/>termin - 3 dni, 9:00"]] --> B>"Push: Jutro termin: Czynsz 1 800 zł"]
    B --> C{"Reakcja"}
    C -->|Oznacz jako zapłacone| D[["Nowa transakcja,<br/>następny termin wyliczony"]]
    C -->|Przypomnij jutro| A
    C -->|Brak reakcji| E[["W dniu terminu sprawdź bank"]]
    E --> F{"Pasująca transakcja bankowa?"}
    F -->|Tak| G[["Rachunek oznaczony sam:<br/>Zapłacono z konta wspólnego"]]
    F -->|Nie, termin minął| H>"! Czynsz po terminie. Zapłacone?"]:::err
    H --> C
    classDef err fill:#FCE6E9,stroke:#C62839,color:#1E2230
```

## FL-09 Usunięcie i cofnięcie (F-05)

```mermaid
flowchart TD
    A([Lista / Szczegóły transakcji]) --> B{"Źródło transakcji"}
    B -->|Ręczna lub paragon| C["Usuń: gest, menu, Delete na web"]
    B -->|Bank| C2["Ukryj: Nie licz w budżecie<br/>usuwanie niedostępne, z wyjaśnieniem"]
    C --> D[["Przeniesienie do kosza,<br/>wiersz znika z animacją"]]
    D --> E>"Snackbar: Usunięto Biedronka -56,14 zł [Cofnij]"]
    E -->|Cofnij ≤ 10 s / Ctrl+Z| F[["Przywrócenie w tym samym miejscu"]]
    E -->|Brak akcji| G[["W koszu 30 dni"]]
    G -->|Ustawienia → Kosz → Przywróć| F
    G -->|31. dzień| H[["Trwałe usunięcie"]]
    C2 --> I>"Ukryto. Transakcja nie wlicza się do budżetu [Cofnij]"]
```

## FL-10 Synchronizacja offline i konflikty (F-27)

```mermaid
sequenceDiagram
    autonumber
    participant UI as Widok
    participant DB as Lokalna baza (SQLCipher)
    participant Q as Kolejka zmian
    participant API as Serwer
    UI->>DB: zapis transakcji (natychmiast, UI aktualizuje tylko nowy wiersz)
    DB->>Q: zmiana {id, pole, wartość, wersja, czas}
    alt Online
        Q->>API: POST /sync (paczki po 100)
        API-->>Q: 200 + nowe wersje
    else Offline
        Q-->>UI: pasek „Offline · 3 zmiany czekają”
        Note over Q: zmiany trwałe, przetrwają restart
        Q->>API: po odzyskaniu sieci: POST /sync
    end
    alt Konflikt na różnych polach
        API-->>Q: scalono automatycznie (per pole, późniejsza wygrywa)
    else Konflikt na kwocie
        API-->>Q: 409 + obie wersje
        Q->>UI: dialog „Kasia zmieniła kwotę na 60 zł, Ty na 56,14 zł. Którą zachować?”
        UI->>API: wybór użytkownika
    end
    API--)UI: zmiany innych członków gospodarstwa (WebSocket / push cichy)
```
