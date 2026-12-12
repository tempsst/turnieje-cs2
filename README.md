# Turnieje CS2: instrukcja krok po kroku

Co robi: strona z listą turniejów CS2. Turnieje z FACEIT dociągają się same co 3 godziny, a resztę dopisujesz ręcznie w arkuszu Google.

## 1. Klucz FACEIT (5 minut)
1. Wejdź na developers.faceit.com i zaloguj się kontem FACEIT.
2. Utwórz nową aplikację, a w niej klucz API typu "Server side".
3. Skopiuj klucz. Nikomu go nie wysyłaj, ani na czacie.

## 2. Konto GitHub i miejsce na stronę
1. Załóż konto na github.com (darmowe).
2. Kliknij "New repository", nazwa: turnieje-cs2, ustaw **Public**, kliknij "Create repository".
3. Kliknij "uploading an existing file" i przeciągnij tam **wszystkie pliki z rozpakowanego folderu** (razem z folderami scripts i .github). Kliknij "Commit changes".
4. Jeśli folderu .github nie widać w repozytorium: kliknij "Add file" > "Create new file", w nazwie wpisz `.github/workflows/update.yml`, wklej zawartość pliku `update.yml.txt` i zapisz.

## 3. Wpisz klucz FACEIT jako sekret
Repozytorium > Settings > Secrets and variables > Actions > New repository secret.
Nazwa: `FACEIT_API_KEY`, wartość: twój klucz. Klucz będzie ukryty.

## 4. Włącz stronę
Settings > Pages > "Deploy from a branch" > branch **main**, folder **/ (root)** > Save.
Po minucie dostaniesz adres strony (u góry tej zakładki).

## 5. Pierwsze pobranie turniejów
Zakładka Actions > "Aktualizacja turniejow" > "Run workflow". Po minucie odśwież stronę.
Jeśli zadanie się wywali (czerwony krzyżyk), otwórz je i skopiuj błąd do czatu.

## 6. Turnieje dodawane ręcznie (Arkusz Google)
1. Nowy arkusz Google, w pierwszym wierszu nagłówki: `nazwa, platforma, organizator, tryb, nagroda, waluta, data, link`.
2. Data w formacie `2026-12-20 18:00`. Tryb: 1v1, 2v2, 5v5.
3. Plik > Udostępnij > Opublikuj w internecie > wybierz arkusz i format **CSV** > Opublikuj. Skopiuj link.
4. W repozytorium otwórz index.html (ołówek), znajdź `const SHEET_CSV_URL=""` i wklej link między cudzysłowy. Zapisz.
Od tej pory wiersze z arkusza pojawiają się na stronie (z dopiskiem "dodane ręcznie").

## Tylko wybrani organizatorzy (opcjonalnie)
Wpisz nazwy organizatorów z FACEIT do pliku organizatorzy.txt (jedna w linii). Pusty = wszystkie turnieje CS2.

## Ograniczenia
- FACEIT API nie podaje nagrody jako liczby. Skrypt próbuje ją wyczytać z nazwy i opisu, a jeśli się nie da, strona pokazuje "nagroda: sprawdź".
- Tryb (1v1, 2v2, 5v5) jest zgadywany z nazwy turnieju, domyślnie 5v5.
