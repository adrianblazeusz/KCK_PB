# 1. Wizja produktu

[← Spis treści](README.md)

## 1.1 Problem

Analiza problemu i obserwacja korzystania z prototypu (zadania 1 i 2) pozwoliły
sformułować trzy hipotezy o barierach. Należy je potwierdzić wywiadami z co najmniej
5 osobami z każdej persony przed etapem E1 (patrz [08-wdrozenie.md](08-wdrozenie.md)):

1. **Ręczne wpisywanie męczy.** Użytkownicy przestają notować wydatki po kilku tygodniach,
   bo przy każdej drobnej płatności muszą „za dużo klikać”.
2. **Pieniądze są wspólne, aplikacje nie.** Pary i rodziny prowadzą budżet w arkuszu albo
   „w głowie”, bo osobne aplikacje nie pokazują wspólnych limitów.
3. **Liczby bez kontekstu nie zmieniają zachowań.** Wykres wydatków za zeszły miesiąc
   jest ciekawy, ale nie mówi, co zrobić dziś. Brakuje informacji „ile mogę jeszcze
   wydać” i „czy zdążę z celem”.

## 1.2 Cel produktu

> Skarbonka Plus pozwala w **mniej niż 5 sekund** zapisać wydatek (albo robi to sama
> dzięki bankowi lub paragonowi) i w każdej chwili odpowiada na pytanie:
> **„Ile mogę jeszcze wydać w tym miesiącu, żeby zdążyć z moimi celami?”**

Cele biznesowe:
* aktywność: co najmniej 40% użytkowników aktywnych w 30. dniu po instalacji, wobec 15%
  dla typowej aplikacji budżetowej,
* model freemium: wersja darmowa z ręcznym wpisywaniem i 1 kontem bankowym, wersja Plus
  (14,99 zł/mies.) z nieograniczonymi kontami, gospodarstwem do 6 osób, OCR i prognozami.

## 1.3 Persony

### Ola, 21 lat, studentka (persona główna)
* Stypendium i praca dorywcza, zarabia 2 600 zł/mies., mieszka w akademiku.
* Płaci głównie BLIK-iem i kartą, czasem gotówką. Telefon ma zawsze w ręce.
* **Cel:** wiedzieć, czy stać ją na wyjazd z przyjaciółmi bez pożyczania od rodziców.
* **Frustracja:** aplikacje „dla dorosłych”, pełne wykresów i żargonu inwestycyjnego.
* **Potrzebuje:** szybkiego dodawania, celu „Wyjazd”, powiadomienia „zostało 120 zł
  na jedzenie do 10.”.

### Marek i Kasia, 34 i 32 lata, rodzice dwójki dzieci
* Dwa konta w różnych bankach, wspólne konto na rachunki, karta kredytowa.
* **Cel:** wspólny budżet na dom i dzieci oraz poduszka finansowa na 6 miesięcy.
* **Frustracja:** spory „kto ile wydał”, zapomniane opłaty (przedszkole, OC).
* **Potrzebują:** synchronizacji obu banków, wspólnych kategorii z prywatnymi wyjątkami,
  przypomnień o rachunkach, miesięcznego podsumowania dla obojga.

### Pan Zbigniew, 67 lat, emeryt
* Emerytura na konto, sporo płatności gotówką, paragony trzyma w kopercie.
* Słabszy wzrok, korzysta z powiększonej czcionki systemowej.
* **Cel:** kontrolować wydatki na leki i opłaty, nie dać się zaskoczyć rachunkiem.
* **Potrzebuje:** dużych przycisków, skanowania paragonów zamiast pisania, jasnych
  komunikatów bez skrótów, pełnej obsługi czytnika ekranu i powiększenia do 200%.

## 1.4 Zakres

### W zakresie wersji 1.0

| Obszar | Funkcje | Priorytet |
|---|---|---|
| Konto użytkownika | rejestracja e-mail / Apple / Google, passkey, biometria, 2FA | M |
| Transakcje | szybkie dodawanie, edycja, cofanie, podział na kategorie, wiele walut | M |
| Synchronizacja bankowa | PSD2 AIS przez agregatora, automatyczna kategoryzacja | M |
| Budżety | limity miesięczne per kategoria, progi, „zostało dziennie” | M |
| Gospodarstwo | do 6 członków, role, wspólne i prywatne konta | M |
| Cele oszczędnościowe | kwota, termin, wpłaty, prognoza osiągnięcia | M |
| Paragony | skan aparatem, OCR, weryfikacja, załącznik do transakcji | S |
| Rachunki | terminy cykliczne, przypomnienia, oznaczanie jako zapłacone | M |
| Raporty | trendy, struktura, porównanie miesięcy, eksport CSV/PDF | S |
| Prognoza | przewidywane saldo na koniec okresu | S |
| Tryb offline | pełne dodawanie i przegląd offline, synchronizacja po połączeniu | M |
| Waluty | kursy NBP, przeliczanie na walutę bazową | M |

### Poza zakresem (W)
* płatności i przelewy z aplikacji (PSD2 PIS),
* inwestycje, kryptowaluty, kredyty i porównywarki ofert,
* rozliczenia podatkowe (PIT),
* wersja na zegarek (planowana jako C w 1.x: tylko szybkie dodanie i saldo).

## 1.5 Metryki sukcesu

| Metryka | Cel | Pomiar |
|---|---|---|
| Czas dodania wydatku ręcznie (od otwarcia aplikacji) | mediana ≤ 5 s | analityka zdarzeń `tx_add_started` / `tx_saved` |
| Udział transakcji dodanych automatycznie (bank + OCR) | ≥ 60% po 30 dniach | źródło transakcji |
| Retencja D30 | ≥ 40% | kohorty |
| Skuteczność OCR (kwota i data poprawne bez edycji) | ≥ 90% paragonów | porównanie z poprawkami użytkownika |
| SUS (System Usability Scale) w testach z 3 personami | ≥ 80 | test użyteczności przed premierą |
| Zgłoszenia dostępności | 0 krytycznych | audyt WCAG 2.1 AA |

## 1.6 Zasady projektowe

1. **Najpierw odpowiedź, potem szczegóły.** Każdy ekran zaczyna się od jednej liczby lub
   zdania, które odpowiada na pytanie użytkownika („Zostało 1 240 zł, ok. 95 zł dziennie”).
2. **Zero zbędnego pisania.** Domyślne wartości, podpowiedzi, automaty (bank, OCR, reguły).
3. **Nic nie ginie.** Każdą operację można cofnąć, usunięcia trafiają na 30 dni do kosza.
4. **Kolor nigdy sam.** Znaczenie zawsze ma też ikonę i tekst (▲ przychód, ▼ wydatek,
   ✓ w normie, ! blisko limitu, ✗ przekroczony), tak jak w prototypie TUI.
5. **Spójność z prototypem.** Pojęcia, kolory i skróty klawiszowe z zadań 1 i 2 zostają
   (np. `Ctrl+N` nowy wydatek, `Ctrl+Z` cofnij), więc użytkownik desktopu czuje się
   jak u siebie.
