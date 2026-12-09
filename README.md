# Kalkulator śladu węglowego transportu (prototyp)

Uruchomienie: `pip install -r requirements.txt`, potem `streamlit run app.py`. Wszystkie testy jednym poleceniem: `python testy/uruchom_testy.py` (pytest, test w Edge i krótszy test w Firefoksie równolegle; Edge: układ 320–1920 px, tryb jasny i ciemny, kontrast WCAG AA, obsługa klawiaturą, cele dotykowe 44 px, prefers-reduced-motion, duża czcionka systemowa (200%); `--bez-przegladarki` pomija przeglądarki; Firefox jest pobierany do katalogu tymczasowego).

## Co robi
- Zlecenie (trasa, masa, objętość, termin, klasa pojazdu) -> cztery warianty (drogowy, kolejowy, kolej z dowozem, intermodalny): CO2, koszt, czas.
- Odległości z mapy: droga (OSRM) i tory (OpenRailRouting, między głównymi stacjami miejscowości), geokodowanie Nominatim. Wszystko darmowe, bez klucza, na danych OpenStreetMap.
- Ważenie kryteriów suwakami; warianty poza terminem są wykluczone z rankingu.
- Import listy zleceń z CSV (wzór: `przyklad_zlecen.csv`) i scenariusz „co by było, gdybyśmy zmienili środek transportu”.
- Raport PDF dla klienta ze źródłami, założeniami i zastrzeżeniem, że to estymacja.
- Walidacja: wpisujesz wynik z uznanego kalkulatora (np. EcoTransIT), aplikacja liczy odchylenie i dodaje je do raportu.

## Wiarygodność - najważniejsze
Współczynniki CO2 dla drogi (7 klas pojazdu), kolei spalinowej i elektrycznej (średnia UE, także wartości dla kontenerów) i przeładunku **zweryfikowano w oryginale GLEC Framework v3.1** (strony i tabele w `data/parametry.csv`). Polski miks energii to szacunek (`SZACUNEK - DO WERYFIKACJI`). Porównanie z EcoTransIT: `walidacja/porownaj.py`.

Wszystkie liczby są w `data/parametry.csv` ze źródłem, rokiem, założeniami i statusem.
- `SZACUNEK`: obliczenie własne (polski miks energii), do weryfikacji.
- `PRZYKŁAD`: koszty, prędkości, czasy, dowóz, gęstość - to nie dane ze źródła, trzeba je ustawić wg ofert i doświadczenia.
- Kolej liczona wg trasy drogowej, jeśli nie podasz km kolejowych. Obie odległości można pobrać z mapy i poprawić ręcznie.

## Dokumentacja
- [Metodyka obliczeń](dokumentacja/metodyka.md): wzory, założenia, ograniczenia.
- [Instrukcja użytkownika](dokumentacja/instrukcja.md): obsługa i format pliku CSV.

## Podział ról
Interfejs: `app.py`. Logika w pakiecie `trasaco2/`: model i dane (`model.py`, `data/`), raport PDF (`report.py`, `fonts/`), routing (`routing.py`), oprawa graficzna (`styl.py`). Walidacja (`walidacja/`), testy (`testy/`), dokumentacja.
