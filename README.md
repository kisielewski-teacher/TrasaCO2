# Kalkulator śladu węglowego transportu (TrasaCO2)

Aplikacja (Python, Streamlit), która porównuje środki transportu towarów pod względem emisji CO₂e, kosztu i czasu. Projekt przygotowywany na konkurs „Razem do zawodu”.

## Uruchomienie na nowym komputerze (Windows)

1. Pobierz jeden plik: [TrasaCO2.bat](https://github.com/kisielewski-teacher/TrasaCO2/releases/latest/download/TrasaCO2.bat).
2. Kliknij go dwa razy. Gdy Windows pokaże ostrzeżenie o nieznanym pliku, wybierz „Więcej informacji”, potem „Uruchom mimo to”.

Plik sam rozpakowuje aplikację (do `%LOCALAPPDATA%\TrasaCO2`), sprawdza, czy jest Python (3.10 lub nowszy) i biblioteki, a potem otwiera aplikację w przeglądarce. Czego brakuje, instaluje sam, bez pytań. Gdy nie ma Pythona, pobiera oficjalny instalator z python.org, sprawdza sumę kontrolną i instaluje go tylko dla bieżącego konta (bez hasła administratora). Przy pierwszym uruchomieniu potrzebny jest internet (biblioteki to ok. 400 MB).

Link działa bez konta GitHub.

Plik buduje `python zbuduj_instalator.py` (wynik w `dist/`). Nowe wydanie powstaje samo po wysłaniu zmian na GitHub (`.github/workflows/wydanie.yml`), więc link zawsze pobiera najnowszą wersję. Kto pobrał cały projekt jako ZIP, może po rozpakowaniu kliknąć `uruchom.bat`.

## Uruchomienie dla programisty

`pip install -r requirements.txt`, potem `python -m streamlit run app.py`. Najszybciej zobaczysz działanie przyciskiem „Pokaż przykład” (Gdańsk – Wrocław, działa bez internetu).

## Co robi

- Zlecenie (skąd, dokąd, masa, objętość, termin) -> siedem wariantów: drogowy, kolejowy, kolej z dowozem, intermodalny, lotniczy, wodny śródlądowy i morski. Dla każdego: CO₂e, koszt, czas i ocena. Rekomendacja przy wagach ustawionych suwakami (ocena w skali logarytmicznej, odporna na skrajne warianty).
- Mapa trasy (droga i kolej na obrysie Polski), rysowana w aplikacji bez kafelków z internetu; dla przykładu działa offline. Trafia też do raportu PDF.
- Odległości z map: droga (OSRM), tory (OpenRailRouting, między głównymi stacjami) i geokodowanie (Nominatim). Darmowe, bez klucza, dane OpenStreetMap.
- Szczegóły modelu: 7 klas pojazdu, 10 rodzajów ładunku kolejowego, cztery trakcje (w tym dwa warianty polskiego miksu energii: KOBiZE i urzędowy wskaźnik CO₂e), chłodnia (+12% i wyciek czynnika chłodniczego), typy statków śródlądowych i morskich, rodzaje przewozu lotniczego.
- Odpowiedniki emisji (drzewa, kilometry autem, litry benzyny, prąd) i raport PDF dla klienta ze źródłami i zastrzeżeniem.
- Import wielu zleceń z CSV (wzór: `przyklad_zlecen.csv`), scenariusz „co by było, gdybyśmy zmienili środek transportu”, raport zbiorczy PDF i szkic fragmentu sprawozdania ESG (zakres 3, kategoria 4) jako Markdown i Word.
- Walidacja: wpisujesz wynik z uznanego kalkulatora (np. EcoTransIT), a aplikacja liczy odchylenie i dodaje je do raportu.
- Zakładka „Dla komisji”: krótkie podsumowanie projektu do pobrania jako PDF lub Word.

## Wiarygodność

Współczynniki CO₂e dla drogi, kolei, lotu, żeglugi śródlądowej i morskiej oraz GWP czynników chłodniczych pochodzą z **GLEC Framework v3.1** (odczytane z oryginału, strony i tabele podane w `trasaco2/data/parametry.csv`). Polski miks energii to wskaźnik KOBiZE. Odpowiedniki emisji to UK Defra 2026.

Każdy parametr ma źródło, rok, założenia i status:

- `ZWERYFIKOWANO`: sprawdzone w oryginale.
- `SZACUNEK`: obliczenie własne (np. polski miks energii bez emisji upstream).
- `PRZYKŁAD`: koszty, prędkości, czasy, dowóz i podobne; to nie dane ze źródła, trzeba je ustawić wg ofert przewoźników.
- `DO WERYFIKACJI`: wartość orientacyjna (np. pochłanianie CO₂ przez drzewo).

Wyniki nie zostały jeszcze porównane z EcoTransIT (narzędzie: `walidacja/porownaj.py`). Wynik jest szacunkiem, a nie certyfikatem.

## Testy

Wszystkie testy jednym poleceniem: `python testy/uruchom_testy.py`. Uruchamia równolegle pytest (logika, aplikacja, PDF i Word, dokumenty), test w Edge (układ 320–1920 px, tryb jasny i ciemny, kontrast WCAG AA, klawiatura, cele dotykowe 44 px, `prefers-reduced-motion`, duża czcionka, XSS, wolne łącze) i test w Firefoksie (to samo w mniejszym zakresie). `--bez-przegladarki` pomija przeglądarki, `TRASACO2_PELNY=1` pokazuje pełny log. Wymaga Node.js, Edge i pobrania `playwright-core` oraz Firefoksa do katalogu tymczasowego (robi to skrypt).

## Dokumentacja

- [Metodyka obliczeń](dokumentacja/metodyka.md): wzory, założenia, ograniczenia.
- [Instrukcja użytkownika](dokumentacja/instrukcja.md): obsługa i format pliku CSV.
- [Podręcznik ucznia](dokumentacja/PODRECZNIK_UCZNIA.md) (wersja PDF obok): uruchomienie, obsługa, zadania dla zespołu, pytania komisji.
- [Podsumowanie dla komisji](dokumentacja/dla_komisji.md), [Karta Projektu (wersja robocza)](dokumentacja/karta_projektu.md) i [scenariusz prezentacji](dokumentacja/scenariusz_prezentacji.md).
- Projekty polityki prywatności i regulaminu (`dokumentacja/`) są odłożone na później i nie są pokazywane w aplikacji.
- Lista zadań: [ToDo.md](ToDo.md).

## Struktura

Interfejs: `app.py`. Logika w pakiecie `trasaco2/`: model i dane (`model.py`, `data/`), raporty PDF, Word i szkic ESG (`report.py`, `fonts/`), routing (`routing.py`), oprawa graficzna (`styl.py`). Walidacja (`walidacja/`), testy (`testy/`), dokumentacja (`dokumentacja/`).
