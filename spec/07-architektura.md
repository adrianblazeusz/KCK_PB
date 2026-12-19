# 7. Architektura, model danych i API

[← Spis treści](README.md)

## 7.1 Architektura systemu

Zasada przejęta z prototypu (zadania 1 i 2):
* **logika domenowa nie zależy od interfejsu**,
* widoki subskrybują zdarzenia i odświeżają tylko to, co się zmieniło.

W prototypie dwa widoki (Textual, PySide6) dzieliły jeden `AppController`. W Skarbonce Plus
aplikacje mobilne i web dzielą jeden pakiet domenowy w TypeScript.

```mermaid
flowchart TB
    subgraph Klienci
        IOS["iOS / Android<br/>React Native (Expo)"]
        WEB["Web<br/>React + Vite (SPA, PWA)"]
        CORE["@skarbonka/core (TypeScript)<br/>model, walidacja, budżety, prognozy,<br/>EventBus, kolejka synchronizacji"]
        LDB[("Lokalna baza<br/>SQLite + SQLCipher / IndexedDB")]
        IOS --> CORE
        WEB --> CORE
        CORE --> LDB
    end

    subgraph Serwer["Chmura (region UE)"]
        GW["API Gateway<br/>TLS 1.3, limity zapytań, WAF"]
        API["API aplikacji<br/>Python 3.12 + FastAPI"]
        WS["Kanał zmian<br/>WebSocket"]
        WRK["Workery w tle<br/>synchronizacja banków, OCR, przypomnienia, raporty PDF"]
        PG[("PostgreSQL 16<br/>szyfrowanie TDE")]
        RD[("Redis<br/>kolejki, cache kursów")]
        S3[("Magazyn plików<br/>paragony, szyfrowane")]
        KMS["KMS / HSM<br/>tokeny bankowe, klucze"]
        GW --> API
        GW --> WS
        API --> PG
        API --> RD
        WRK --> PG
        WRK --> RD
        WRK --> S3
        API --> KMS
        WRK --> KMS
    end

    subgraph Zewnętrzne
        AGG["Agregator PSD2 AIS<br/>licencjonowany"]
        OCR["Usługa OCR<br/>dokumenty, region UE"]
        NBP["API NBP<br/>kursy walut"]
        PUSH["APNs / FCM / Web Push"]
        MAIL["E-mail transakcyjny"]
    end

    CORE <-->|HTTPS REST + sync| GW
    CORE <-->|WebSocket| WS
    WRK --> AGG
    WRK --> OCR
    WRK --> NBP
    WRK --> PUSH
    API --> MAIL
```

Decyzje technologiczne:

| Obszar | Wybór | Uzasadnienie |
|---|---|---|
| Mobile | React Native (Expo, nowa architektura) | jeden kod iOS/Android, dojrzałe wsparcie dostępności, wspólny TypeScript z web |
| Web | React 19 + Vite, PWA | dostępność i semantyczny HTML lepsze niż w renderowanych na canvasie frameworkach; instalowalna PWA |
| Logika wspólna | pakiet `@skarbonka/core` (TS) | odpowiednik `model/` + `controller/` z prototypu; testy jednostkowe bez UI (test architektury: brak importów `react*` w core) |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Alembic | kontynuacja prototypu (logika budżetów, statystyk, NBP, import/eksport do przeniesienia), typowanie, OpenAPI z kodu |
| Baza | PostgreSQL 16 | transakcje ACID, JSONB na metadane, partycjonowanie `transactions` po miesiącach |
| Kwoty | liczby całkowite w groszach (`bigint`) | jak w prototypie: brak błędów zaokrągleń; kurs jako `numeric(12,6)` |

## 7.2 Model danych

```mermaid
erDiagram
    USER ||--o{ MEMBERSHIP : "należy do"
    HOUSEHOLD ||--o{ MEMBERSHIP : "ma członków"
    HOUSEHOLD ||--o{ INVITE : "wysyła"
    HOUSEHOLD ||--o{ ACCOUNT : "posiada"
    USER ||--o{ ACCOUNT : "jest właścicielem"
    BANK_CONNECTION ||--o{ ACCOUNT : "synchronizuje"
    USER ||--o{ BANK_CONNECTION : "udziela zgody"
    ACCOUNT ||--o{ TRANSACTION : "zawiera"
    CATEGORY ||--o{ TRANSACTION : "klasyfikuje"
    TRANSACTION ||--o{ SPLIT : "dzieli się na"
    TRANSACTION ||--o{ ATTACHMENT : "ma załączniki"
    RECEIPT ||--o| TRANSACTION : "dokumentuje"
    HOUSEHOLD ||--o{ CATEGORY : "definiuje"
    HOUSEHOLD ||--o{ BUDGET : "planuje"
    CATEGORY ||--o{ BUDGET : "ma limit"
    HOUSEHOLD ||--o{ GOAL : "oszczędza"
    GOAL ||--o{ GOAL_ENTRY : "wpłaty"
    HOUSEHOLD ||--o{ BILL : "płaci"
    BILL ||--o{ TRANSACTION : "rozliczony przez"
    HOUSEHOLD ||--o{ RULE : "kategoryzuje"
    USER ||--o{ NOTIFICATION : "otrzymuje"
    USER ||--o{ DEVICE : "używa"

    USER {
        uuid id PK
        string email UK
        string name
        string base_currency "ISO 4217, domyślnie PLN"
        int period_start_day "1-28"
        string theme "light|dark|system|contrast"
        string plan "free|plus"
        timestamptz deleted_at "karencja 14 dni"
    }
    HOUSEHOLD {
        uuid id PK
        string name
        uuid owner_id FK
    }
    MEMBERSHIP {
        uuid user_id PK, FK
        uuid household_id PK, FK
        string role "owner|member|viewer"
        timestamptz joined_at
    }
    INVITE {
        uuid id PK
        uuid household_id FK
        string token_hash
        string role
        timestamptz expires_at "7 dni"
        timestamptz used_at
    }
    ACCOUNT {
        uuid id PK
        uuid household_id FK
        uuid owner_id FK
        uuid bank_connection_id FK "null dla ręcznych"
        string name
        string type "bank|cash|card|savings"
        string currency
        bigint initial_cents
        string visibility "shared|private"
    }
    BANK_CONNECTION {
        uuid id PK
        uuid user_id FK
        string provider_id
        string status "active|expiring|expired|error"
        timestamptz consent_expires_at "180 dni"
        timestamptz last_sync_at
        bytes token_encrypted "KMS"
    }
    TRANSACTION {
        uuid id PK
        uuid account_id FK
        uuid category_id FK
        uuid author_id FK
        string kind "income|expense|transfer"
        bigint amount_cents "zawsze > 0"
        string currency
        numeric rate "kurs NBP z dnia"
        bigint base_cents "w walucie głównej"
        date date
        string note
        string merchant
        string source "manual|bank|receipt|bill"
        string external_id UK "id z banku, deduplikacja"
        bool hidden "nie licz w budżecie"
        int version "synchronizacja"
        timestamptz deleted_at "kosz 30 dni"
    }
    SPLIT {
        uuid id PK
        uuid transaction_id FK
        uuid category_id FK
        bigint amount_cents
    }
    CATEGORY {
        uuid id PK
        uuid household_id FK
        string name
        string icon
        string color "cat-1..cat-8"
        string kind "income|expense"
        bool archived
    }
    BUDGET {
        uuid id PK
        uuid household_id FK
        uuid category_id FK "null = limit całkowity"
        bigint limit_cents
        bool rollover
        date valid_from
    }
    GOAL {
        uuid id PK
        uuid household_id FK
        string name
        string icon
        bigint target_cents
        date deadline
        uuid account_id FK
        timestamptz achieved_at
    }
    GOAL_ENTRY {
        uuid id PK
        uuid goal_id FK
        bigint amount_cents "ujemna = wypłata"
        date date
    }
    BILL {
        uuid id PK
        uuid household_id FK
        string name
        bigint amount_cents
        bool estimated
        string interval "week|month|quarter|year|custom"
        date next_due
        int remind_days_before "domyślnie 3"
        uuid account_id FK
    }
    RULE {
        uuid id PK
        uuid household_id FK
        string match_field "note|merchant"
        string pattern
        uuid category_id FK
        int priority
    }
    RECEIPT {
        uuid id PK
        uuid transaction_id FK
        string status "pending|done|failed"
        jsonb ocr_result "pola + pewność"
    }
    ATTACHMENT {
        uuid id PK
        uuid transaction_id FK
        string storage_key
        string mime
        int size_bytes
    }
    NOTIFICATION {
        uuid id PK
        uuid user_id FK
        string type
        jsonb payload
        timestamptz read_at
    }
    DEVICE {
        uuid id PK
        uuid user_id FK
        string platform
        string push_token
        timestamptz last_seen_at
    }
```

Mapowanie na prototyp: `Transaction`, `Category`, `Account`, `Budget` i `RecurringRule`
(teraz `BILL`) z `skarbonka/model/entities.py` przechodzą 1:1, uzupełnione o `household_id`,
`author_id`, `source`, `version`. Kwoty pozostają w groszach.

## 7.3 Kontrakt API (REST, JSON)

* Bazowy adres: `https://api.skarbonka.app/v1`.
* Autoryzacja: `Authorization: Bearer <access token JWT, 15 min>` i refresh token
  w bezpiecznym magazynie urządzenia.
* Specyfikacja OpenAPI 3.1 generowana z kodu jest częścią odbioru.
* Błędy mają format [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457):

```json
{
  "type": "https://api.skarbonka.app/problems/validation",
  "title": "Niepoprawne dane",
  "status": 422,
  "errors": { "amount_cents": "Kwota musi być większa od zera" }
}
```

Klucze `errors` odpowiadają polom formularza, tak jak `ValidationError` w prototypie,
dzięki czemu klient pokazuje błąd przy właściwym polu.

| Metoda i ścieżka | Opis | Wymaganie |
|---|---|---|
| `POST /auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout` | konto i sesje | F-01 |
| `POST /auth/oauth/{apple\|google}` | logowanie dostawcą | F-01 |
| `POST /auth/2fa/verify`, `GET/DELETE /me/devices/{id}` | 2FA, urządzenia | F-02 |
| `GET/PATCH /me` | profil i ustawienia | F-03, F-28 |
| `GET /households/{hid}/transactions?from&to&category&account&author&source&q&cursor` | lista ze stronicowaniem kursorowym (50) | F-08 |
| `POST /households/{hid}/transactions` | dodanie | F-04 |
| `PATCH /transactions/{id}` (nagłówek `If-Match: <version>`) | edycja, 409 przy konflikcie | F-05, F-27 |
| `DELETE /transactions/{id}` / `POST /transactions/{id}/restore` | kosz i przywracanie | F-05 |
| `PUT /transactions/{id}/splits` | podział | F-07 |
| `POST /transactions/{id}/attachments` (multipart) | załącznik | F-21 |
| `GET/POST/PATCH/DELETE /households/{hid}/categories`, `/rules` | kategorie, reguły | F-09 |
| `GET /banks?q=` | lista banków agregatora | F-10 |
| `POST /bank-connections` → `{redirect_url}`; `POST /bank-connections/{id}/complete` | zgoda PSD2 | F-10 |
| `POST /bank-connections/{id}/sync`, `DELETE /bank-connections/{id}` | synchronizacja, rozłączenie | F-11, F-12 |
| `GET/PUT /households/{hid}/budgets?period=2026-12` | budżety i ich stan | F-13 |
| `GET /households/{hid}/summary?period=2026-12` | podsumowanie pulpitu (bezpieczna kwota, alerty) | F-14 |
| `POST /households`, `POST /households/{hid}/invites`, `POST /invites/{token}/accept\|decline` | gospodarstwo | F-16 |
| `GET/POST/PATCH /households/{hid}/goals`, `POST /goals/{id}/entries` | cele | F-18 |
| `POST /receipts` (multipart) → `202 {id}`; `GET /receipts/{id}` | OCR asynchroniczny | F-20 |
| `GET/POST/PATCH /households/{hid}/bills`, `POST /bills/{id}/paid` | rachunki | F-22 |
| `GET /households/{hid}/reports/trend?months=6`, `/structure`, `/forecast` | raporty | F-24, F-25 |
| `GET /households/{hid}/export?format=csv\|pdf`, `POST /households/{hid}/import` | eksport, import | F-26 |
| `POST /sync` | paczka zmian offline (maks. 100), odpowiedź: zastosowane, konflikty, zmiany serwera od `since` | F-27 |
| `GET /rates?date=2026-12-18` | kursy NBP (cache) | F-06 |
| `GET /notifications`, `POST /notifications/read` | centrum powiadomień | F-29 |
| `POST /me/export`, `DELETE /me` | RODO | F-30 |

Przykład: dodanie transakcji.

```http
POST /v1/households/7c1e…/transactions
Idempotency-Key: 5b0f2c1e-…        # ponowienie z kolejki offline nie tworzy duplikatu
Content-Type: application/json

{
  "client_id": "5b0f2c1e-…",
  "account_id": "a91d…",
  "category_id": "c-food",
  "kind": "expense",
  "amount_cents": 1250,
  "currency": "PLN",
  "date": "2026-12-18",
  "note": "Kawa"
}
```

```json
201 Created
{
  "id": "5b0f2c1e-…",
  "version": 1,
  "base_cents": 1250,
  "rate": "1.000000",
  "budget": { "category_id": "c-food", "spent_cents": 62768, "limit_cents": 100000,
              "level": "ok", "percent": 63 }
}
```

Odpowiedź zawiera stan budżetu dotkniętej kategorii. Klient aktualizuje jeden pasek
bez pobierania całej listy budżetów (zasada częściowego odświeżania).

Kanał WebSocket `wss://api.skarbonka.app/v1/stream` wysyła zdarzenia o tej samej
semantyce, co `EventBus` prototypu: `transaction.added|updated|deleted`, `budget.changed`,
`rates.updated`, `goal.changed`, `member.joined`.

## 7.4 Integracje

| Usługa | Zastosowanie | Wymagania wobec dostawcy | Obsługa błędów |
|---|---|---|---|
| Agregator PSD2 AIS | konta i transakcje z polskich banków | licencja AIS w UE (KNF lub paszport), pokrycie ≥ 15 największych banków w Polsce, webhooki, dane w UE | ponowienia wykładnicze (1, 5, 15 min, 1 h), status `error` na karcie konta, push po 24 h niepowodzeń |
| OCR dokumentów | odczyt paragonów i e-paragonów | przetwarzanie w UE, umowa powierzenia, brak trenowania na danych klienta, pewność per pole | kolejka i ponowienie; po 3 nieudanych próbach status `failed` i formularz ręczny z miniaturą |
| API NBP | kursy średnie tabeli A (`api.nbp.pl/api/exchangerates/tables/A`) | publiczne, bez klucza | cache w Redis 24 h; brak kursu z dnia oznacza kurs z ostatniego notowania (jak `CurrencyService` w prototypie) |
| APNs / FCM / Web Push | powiadomienia | | nieaktywne tokeny usuwane po błędzie `Unregistered` |

Wybór konkretnych dostawców agregatora i OCR odbywa się w etapie E0 (patrz
[08-wdrozenie.md](08-wdrozenie.md)) według powyższych wymagań.

## 7.5 Bezpieczeństwo i prywatność

* **Uwierzytelnianie:**
  * hasła Argon2id,
  * passkeys (WebAuthn),
  * 2FA TOTP,
  * rotacja refresh tokenów z wykrywaniem ponownego użycia.
* **Autoryzacja:** każde zapytanie sprawdza członkostwo i rolę w gospodarstwie (RBAC),
  a zapytania do bazy filtrowane są przez `household_id` (Row Level Security w PostgreSQL).
  Transakcje kont prywatnych są widoczne tylko dla właściciela konta.
* **Dane bankowe:** tokeny agregatora szyfrowane kluczem z KMS i dostępne tylko dla
  workerów synchronizacji. Aplikacja nigdy nie widzi danych logowania do banku.
* **Urządzenie:**
  * lokalna baza szyfrowana kluczem z Keychain / Keystore,
  * blokada aplikacji,
  * rozmycie podglądu w przełączniku zadań,
  * certificate pinning,
  * wykrywanie roota / jailbreaka (ostrzeżenie, nie blokada).
* **Logi:** bez kwot, opisów i danych osobowych. Identyfikatory są pseudonimizowane.
* **RODO:**
  * podstawa: umowa (świadczenie usługi) oraz zgoda (analityka, lokalizacja do podpowiedzi),
  * DPIA dla danych bankowych,
  * retencja: dane konta do usunięcia konta + 14 dni, kopie zapasowe 35 dni, logi 90 dni.
