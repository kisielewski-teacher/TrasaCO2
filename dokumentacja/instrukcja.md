# Instrukcja użytkownika

## Uruchomienie

1. Zainstaluj zależności: `pip install -r requirements.txt`.
2. Uruchom aplikację: `streamlit run app.py`.
3. Otwórz w przeglądarce adres `http://localhost:8501`.

## Ważenie kryteriów

Formularz zaczyna się od transportu samochodowego: po jego danych od razu widać CO₂e, koszt i czas. Niżej są inne sposoby transportu (tam wybierasz trakcję kolejową; domyślnie „elektryczna (Polska, CO₂e)”, czyli polski miks energii, a „elektryczna” to średnia UE). W części „Porównanie wariantów” ustaw suwakami wagi CO₂e, kosztu i czasu (0–10). Wagi wpływają na rekomendację, ale nie na same wyniki. Przynajmniej jedna waga musi być większa od zera.

## Pojedyncze zlecenie

1. Wpisz miejscowości „Skąd” i „Dokąd”, a potem kliknij „Oblicz odległości z mapy (droga i kolej)”. Obliczenie trwa kilka sekund. Nazwy trafiają do serwerów OpenStreetMap (Nominatim), OSRM i OpenRailRouting.
2. Sprawdź i w razie potrzeby popraw odległości. Kolej jest liczona po torach między głównymi stacjami obu miejscowości (bez dojazdu do terminala), więc to szacunek. Jeśli trasy kolejowej nie da się wyznaczyć albo wynik jest nieprawdopodobny, aplikacja pokaże ostrzeżenie, a pole kolejowe zostanie puste (0 = taka sama jak drogowa) i wpiszesz je ręcznie.
3. Podaj masę, objętość, termin (0 = brak) i klasę pojazdu drogowego. Przy małych przesyłkach wybierz „Automatycznie z masy”: aplikacja dobierze mniejszy pojazd, który ma wyższą emisję na tonokilometr niż duży zestaw.
4. Zaznacz, czy nadawca i odbiorca mają bocznicę kolejową. Bez bocznicy kolej jest dostępna tylko w wariancie intermodalnym. Wybierz też rodzaj ładunku na kolei (średni, kontener lub konkretny towar) i zaznacz „Transport w kontrolowanej temperaturze”, jeśli przesyłka jedzie w chłodni.
5. Odczytaj tabelę wariantów, karty z rekomendacją i wykres CO₂e.
6. Wpisz nazwę klienta i pobierz raport PDF.

## Import CSV i scenariusz

Wczytaj plik CSV z listą zleceń. Wzór: `przyklad_zlecen.csv`.

Kolumny wymagane: `id`, `skad`, `dokad`, `km_drogowe`, `masa_t`, `objetosc_m3`, `termin_dni`.

Kolumny opcjonalne:

- `km_kolejowe`: odległość kolejowa (puste = jak drogowa),
- `obecny_wariant`: Drogowy, Kolejowy, Kolej z dowozem lub Intermodalny (puste = Drogowy),
- `bocznica_nadawca` i `bocznica_odbiorca`: tak lub nie; albo samo `bocznica` dla obu stron,
- `klasa_pojazdu`: jedna z klas z formularza, np. „Zestaw 34–40 t”, albo „Automatycznie z masy” (puste = zestaw 34–40 t),
- `dowoz_nadawca_km` i `dowoz_odbiorca_km`: dowóz drogowy do terminala (lotniska, portu) po stronie nadawcy i odbiorcy w km (puste = domyślny `dowoz_km`, 0 = terminal na miejscu),
- `powrot_pojazdu`: „Wliczony w stawkę przewoźnika” albo „Pusty powrót doliczony” (puste = wliczony),
- `norma_euro`: max EURO 2, EURO 3, EURO 4 albo „EURO 5 lub nowsza (w tym VI)” (puste = EURO 5 lub nowsza; wpływa tylko na opłatę e-TOLL),
- `rok_etoll`: 2026 albo 2027, rok stawek e-TOLL (puste = 2027),
- `kierowcy`: 1 lub 2 (puste = 1; wpływa na czas przewozu drogowego),
- `paliwo_drogowe`: Diesel, Elektryczny, CNG, LNG lub HVO (puste = Diesel),
- `prad_ladowania`: tylko dla elektrycznego, „Polska, CO₂e (rozporządzenie)” (domyślnie) albo „Polska, tylko spalanie (KOBiZE)”,
- `ladunek_kolej`: „Średni (drobnicowy)”, „Kontener” albo nazwa towaru z listy w formularzu, np. „Samochody” lub „Zboża” (puste = średni).
- `chlodnia`: tak lub nie, transport w kontrolowanej temperaturze (+12% CO₂e drogi i kolei; puste = nie).

Zasady pliku:

- kodowanie UTF-8 lub cp1250, separator przecinek lub średnik,
- do 5000 wierszy i 5 MB,
- liczby dodatnie, w granicach z formularza (np. odległość do 20 000 km),
- błędy są zgłaszane po polsku z numerem wiersza.

Scenariusz „co by było, gdybyśmy zmienili środek transportu” przelicza całą listę dla wybranego wariantu docelowego, od minimalnej odległości, opcjonalnie tylko dla wybranych tras. Zlecenia poza terminem lub bez wymaganej bocznicy zostają bez zmian. Wynik można pobrać jako CSV lub raport zbiorczy PDF.

## Źródła i walidacja

Zakładka pokazuje wszystkie współczynniki ze źródłem, rokiem, założeniami i statusem:

- ZWERYFIKOWANO: sprawdzone w oryginale GLEC v3.1,
- SZACUNEK: obliczenie własne do weryfikacji,
- PRZYKŁAD: wartość orientacyjna, którą trzeba zastąpić własną (koszty, prędkości, dowóz).

Do walidacji wpisz wynik tego samego zlecenia z innego kalkulatora (np. EcoTransIT). Aplikacja policzy odchylenie i doda je do raportu PDF.

## Raport PDF

Raport zawiera dane zlecenia, porównanie wariantów, rekomendację, walidację (jeśli wpisano) oraz tabelę źródeł. Domyślnie tabela zawiera tylko parametry użyte w obliczeniu (kilka stron); pole „Pełna tabela źródeł” dołącza wszystkie. Na początku jest zastrzeżenie, że to estymacja, oraz ostrzeżenie o wartościach przykładowych. Raport nie jest certyfikatem emisji.

## Szkic raportu ESG

Po wczytaniu CSV w zakładce „Import CSV i scenariusz” przycisk „Pobierz szkic fragmentu raportu ESG” zapisuje plik Markdown (albo, drugim przyciskiem, dokument Word .docx) z wynikami (zakres 3, kategoria 4), krótką metodyką i ograniczeniami. Pola w nawiasach kwadratowych uzupełnia organizacja. To szkic do wklejenia w sprawozdanie, nie gotowy dokument zgodny z normą.

## Pokaż przykład i podsumowanie dla komisji

Przycisk „Pokaż przykład” w zakładce „Pojedyncze zlecenie” wypełnia formularz przykładowym zleceniem (Gdańsk – Wrocław, 24 t, bocznice po obu stronach), bez korzystania z sieci. Pod przyciskami pojawia się mapa z trasą drogową (linia ciągła) i kolejową (przerywana); po „Oblicz odległości z mapy” pokazuje trasy dla wpisanych miejscowości, a po ich zmianie znika. Ta sama mapa trafia do raportu PDF. Zakładka „Dla komisji” zawiera krótkie podsumowanie projektu (problem, rozwiązanie, wyróżniki, ograniczenia, źródła), które można pobrać jako PDF albo dokument Word. Liczby w nim (warianty, parametry, parametry zweryfikowane) są liczone z modelu, więc się nie dezaktualizują.
