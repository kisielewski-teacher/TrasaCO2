# TrasaCO2: podręcznik ucznia

Stan projektu opisany na podstawie kodu i dokumentacji z 24 grudnia 2026 r.

## 1. Co to jest

TrasaCO2 to kalkulator śladu węglowego transportu towarów. Podajesz, skąd i dokąd jedzie ładunek, ile waży i na kiedy ma być dostarczony. Program:

1. pobiera z map odległość drogową i kolejową (albo wpisujesz ją sam),
2. liczy dla siedmiu wariantów transportu emisję CO₂e, koszt i czas,
3. rekomenduje wariant według wag, które ustawiasz suwakami,
4. tworzy raport PDF dla klienta ze źródłami i zastrzeżeniem, że to szacunek.

Siedem wariantów: **drogowy, kolejowy, kolej z dowozem, intermodalny, lotniczy, wodny śródlądowy, morski**.

> **Zasada uczciwości:** wynik to szacunek na wartościach domyślnych, a nie certyfikat emisji i nie raport zgodny z normą ISO 14083. Koszty, prędkości i czasy obsługi są na razie **przykładowe** (status PRZYKŁAD). Nie podawaj ich jako faktów.

## 2. Uruchomienie (Windows)

**Sposób A: jeden plik (dla użytkownika).** Opiekun przekazuje plik `TrasaCO2.bat`.

1. Kliknij go dwa razy. Gdy Windows ostrzeże o nieznanym pliku, wybierz „Więcej informacji”, potem „Uruchom mimo to”.
2. Plik sam rozpakuje program do folderu `%LOCALAPPDATA%\TrasaCO2`, sprawdzi Pythona (3.10 lub nowszy) i biblioteki, a czego brakuje, doinstaluje. Pierwsze uruchomienie potrzebuje internetu i trwa kilka minut (biblioteki mają ok. 400 MB).
3. Po chwili otworzy się przeglądarka z aplikacją. **Nie zamykaj czarnego okna**, bo to ono uruchamia program. Aby zakończyć pracę, zamknij to okno.

**Sposób B: folder projektu (dla zespołu).** W folderze `C:\Programy\TrasaCO2` kliknij `uruchom.bat`. Działa tak samo, ale używa kodu z tego folderu, więc widać w nim Wasze zmiany.

**Sposób C: z terminala w VS Code.** Otwórz folder projektu (**Plik → Otwórz folder**), otwórz terminal i wpisz:

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

Aplikacja działa pod adresem `http://localhost:8501`. Zatrzymasz ją skrótem `Ctrl+C`.

Plik `TrasaCO2.bat` jest kopią programu z chwili jego zbudowania (`python zbuduj_instalator.py`). Zmiany w kodzie pojawią się w nim dopiero po zbudowaniu pliku od nowa.

## 3. Pierwsze pięć minut

1. Wejdź w zakładkę **Pojedyncze zlecenie** i kliknij **Pokaż przykład**. Formularz wypełni się zleceniem Gdańsk – Wrocław, 24 t, termin 5 dni, bocznice po obu stronach. Ten przykład działa bez internetu. Pod przyciskami zobaczysz mapę: droga to linia ciągła, kolej przerywana.
2. Zobacz najpierw karty **Transport samochodowy** (CO₂e, koszt, czas), potem tabelę **Porównanie wariantów**, kartę z rekomendacją i wykres CO₂e.
3. Przesuń suwaki wag (np. dużo na czas) i zobacz, czy rekomendacja się zmieni.
4. Rozwiń **Co to znaczy w praktyce?**: emisja przeliczona na drzewa i kilometry autem.
5. Kliknij **Pobierz raport PDF**.

## 4. Jak wprowadzić własne zlecenie

Formularz ma trzy części: **Transport samochodowy**, **Inne sposoby transportu** i **Porównanie wariantów**.

1. Wpisz miejscowości **Skąd** i **Dokąd**, potem kliknij **Oblicz odległości z mapy (droga i kolej)**. To trwa kilka sekund i wymaga internetu. Nazwy miejscowości trafiają do publicznych serwerów OpenStreetMap, więc nie wpisuj danych osobowych ani adresów prawdziwych klientów.
2. Sprawdź odległości i w razie potrzeby popraw je ręcznie. Kolej jest liczona po torach między głównymi stacjami, więc to przybliżenie. Pole **Odległość kolejowa** równe 0 oznacza „tyle samo co drogowa”.
3. Podaj masę, objętość i termin (0 = brak terminu). Przy klasie pojazdu **Automatycznie z masy** program dobierze pojazd; mały pojazd ma większą emisję na tonokilometr niż duży zestaw.
4. Wybierz dane przewozu drogowego: **paliwo** (diesel, elektryczny, CNG, LNG, HVO), liczbę **kierowców**, **normę Euro**, rok stawek **e-TOLL** i **powrót pojazdu**.
5. Zaznacz, czy nadawca i odbiorca mają bocznicę kolejową, i wybierz rodzaj ładunku na kolei oraz trakcję. Domyślna to **elektryczna (Polska, CO₂e)**, czyli polski miks energii; „elektryczna” oznacza średnią UE, „elektryczna (Polska)” sam CO₂ ze spalania (KOBiZE), jest też „spalinowa”.
6. W razie potrzeby rozwiń **Opcje zaawansowane** (lotnisko, droga wodna, port morski, chłodnia). Możesz też wpisać terminale intermodalne i długość dowozów.
7. Wpisz nazwę klienta i pobierz raport PDF. Raport jest skrócony (tylko użyte parametry); pole **Pełna tabela źródeł** dołącza wszystkie.

### Co liczy transport drogowy

| Element | Jak działa |
| --- | --- |
| Paliwo | diesel wg GLEC, CNG i LNG też, gdy GLEC podaje wartość dla klasy (np. zestaw 34–40 t: LNG nie jest lepsze od diesla); pozostałe CNG i LNG, HVO i napęd elektryczny to szacunki. HVO mocno zależy od surowca, a elektryczny od wskaźnika prądu (domyślnie ten sam co dla kolei) |
| Kierowca | przerwy i odpoczynek wg rozp. (WE) 561/2006: 45 min po 4,5 h jazdy i 11 h odpoczynku po 9 h; załoga dwuosobowa to uproszczenie |
| e-TOLL | stawki z obwieszczeń na 2026 i 2027 r.; zależą od masy i normy Euro. Wpływa na koszt, nie na CO₂e |
| Pusty powrót | opcjonalnie dolicza koszt powrotu bez ładunku; CO₂e bez zmian, bo GLEC zawiera średni udział pustych przebiegów |

Pod tabelą jest **próg opłacalności kolei**: od ilu kilometrów kolej wygrywa z drogą dla tego zlecenia (koszt, CO₂e, czas). Na dole strony jest sekcja **Własne stawki i czasy z ofert przewoźników**, która zastępuje wartości przykładowe.

### Dlaczego wariant jest „niedostępny”?

| Wariant | Kiedy jest dostępny |
| --- | --- |
| Kolejowy | bocznica u nadawcy **i** odbiorcy |
| Kolej z dowozem | bocznica po jednej stronie |
| Intermodalny | zawsze (dowóz, kolej, odbiór) |
| Lotniczy | zaznaczone „Lotnisko cargo przy nadawcy i odbiorcy” |
| Wodny śródlądowy | zaznaczone „Droga wodna przy nadawcy i odbiorcy” |
| Morski | zaznaczone „Port morski przy nadawcy i odbiorcy” |

Wariant, który nie mieści się w terminie, jest wyłączony z oceny. Gdy żaden nie mieści się w terminie, program ostrzeże o tym.

### Jak czytać wynik

| Co widzisz | Co to znaczy |
| --- | --- |
| Ocena (niżej = lepiej) | średnia ważona wyników CO₂e, kosztu i czasu; rekomendowany jest wariant z najniższą oceną |
| „niedostępny lub poza terminem” | wariant jest wyłączony z oceny (patrz tabela wyżej) |
| Żółte ostrzeżenie | np. trasa krótsza niż próg opłacalności kolei policzony z modelu (od ilu km kolej jest tańsza niż droga) |
| Odpowiedniki emisji | ilustracja skali, a nie wynik pomiaru |

Wagi zmieniają tylko rekomendację, a nie sam wynik CO₂e, kosztu i czasu. Przynajmniej jedna waga musi być większa od zera.

## 5. Import wielu zleceń (CSV) i scenariusz

W zakładce **Import CSV i scenariusz** pobierz **przykładowy plik CSV**, zmień go w Excelu lub Notatniku i wczytaj z powrotem.

- Kolumny wymagane: `id`, `skad`, `dokad`, `km_drogowe`, `masa_t`, `objetosc_m3`, `termin_dni`. W pliku odległości wpisujesz sam, bo mapa działa tylko w formularzu.
- Kolumny opcjonalne: `km_kolejowe`, `obecny_wariant`, `bocznica_nadawca`, `bocznica_odbiorca` (albo samo `bocznica`), `klasa_pojazdu`, `ladunek_kolej`, `paliwo_drogowe`, `prad_ladowania`, `kierowcy`, `norma_euro`, `rok_etoll`, `powrot_pojazdu`, `dowoz_nadawca_km`, `dowoz_odbiorca_km`, `chlodnia`, `czynnik_chlodniczy`, `lotnisko`, `droga_wodna`, `port_morski`, `km_lotnicze`, `km_wodne`, `km_morskie`, `rodzaj_lotu`, `statek`, `statek_morski`. Pełne opisy wartości są w zakładce **Pomoc**.
- Plik: UTF-8 lub cp1250, separator przecinek albo średnik, do 5000 wierszy i 5 MB. Błędy są zgłaszane po polsku z numerem wiersza.

**Scenariusz „co by było, gdybyśmy zmienili środek transportu”:** wybierz wariant docelowy, minimalną długość trasy i (opcjonalnie) konkretne trasy. Program pokaże łączną zmianę CO₂e, kosztu i czasu. Zlecenia poza terminem albo bez wymaganej bocznicy zostają bez zmian. Wynik pobierzesz jako CSV albo raport zbiorczy PDF.

## 6. Raporty i pliki do pobrania

| Plik | Skąd go wziąć |
| --- | --- |
| Raport PDF zlecenia | zakładka Pojedyncze zlecenie |
| Raport zbiorczy PDF, wyniki CSV | zakładka Import CSV i scenariusz |
| Szkic fragmentu raportu ESG (Markdown, Word) | zakładka Import CSV i scenariusz |
| Podsumowanie dla komisji (PDF, Word) | zakładka Dla komisji |

Szkic ESG dotyczy zakresu 3, kategorii 4. Pola w nawiasach kwadratowych uzupełnia organizacja. To szkic do wklejenia w sprawozdanie, a nie gotowy dokument zgodny z normą.

## 7. Źródła, statusy i walidacja

Zakładka **Źródła i walidacja** pokazuje każdy parametr ze źródłem, rokiem, założeniami i statusem:

| Status | Znaczenie | Co wolno powiedzieć |
| --- | --- | --- |
| ZWERYFIKOWANO | sprawdzone w oryginale GLEC Framework v3.1 | „pochodzi z GLEC, tabela i strona w pliku” |
| SZACUNEK | obliczenie własne (np. polski miks energii kolei, paliwa alternatywne) | „to nasz szacunek” |
| UŻYTKOWNIK | stawka wpisana przez użytkownika | „pochodzi z oferty, którą wpisaliśmy” |
| PRZYKŁAD | koszty, prędkości, czasy, dowóz, gęstość | „wartość przykładowa, do zastąpienia ofertami” |
| DO WERYFIKACJI | wartość orientacyjna (np. pochłanianie CO₂ przez drzewo) | „jeszcze niepotwierdzone w źródle” |

**Walidacja** to porównanie z innym kalkulatorem. Wpisujesz wynik tego samego zlecenia z EcoTransIT, a program liczy odchylenie w procentach i dodaje je do raportu PDF. Do tej pory takiego porównania nie wykonano (patrz zadanie 3).

## 8. Jak to działa

**Wzór podstawowy:** emisja [kg CO₂e] = masa [t] × odległość [km] × współczynnik [kg CO₂e/tkm].

Przykład: 20 t na 700 km zestawem 34–40 t daje 20 × 700 × 0,101 = 1 414 kg CO₂e. Koleją przy domyślnym polskim miksie: 20 × 700 × 0,0194 = 272 kg CO₂e, a przy średniej UE (trakcja „elektryczna”) 161 kg CO₂e.

- Emisja jest liczona w ujęciu WTW (well-to-wheel): spalanie paliwa oraz jego wytworzenie i dostarczenie.
- Wariant z dowozem lub przeładunkiem dodaje dowóz drogowy (domyślnie 50 km po każdej stronie) i emisję przeładunku (1,3 kg CO₂e na tonę za operację).
- **Koszt** = masa rozliczeniowa × odległość × stawka za tkm, a na drodze dodatkowo opłata e-TOLL (od kilometra i pojazdu). Na kolei dochodzi opłata za obsługę każdej użytej bocznicy (15 zł za tonę, PRZYKŁAD). Masa rozliczeniowa to większa z wartości: masa albo objętość × 0,25 t/m³.
- **Czas:** na drodze jazda (70 km/h) z przerwami i odpoczynkiem kierowcy; na kolei odległość ÷ średnia prędkość handlowa plus oczekiwanie na pociąg; do tego przeładunki.
- **Ocena:** CO₂e, koszt i czas są sprowadzane do skali 0–1 w skali logarytmicznej. Dzięki temu skrajny wariant (np. lotniczy) nie spłaszcza różnic między pozostałymi. Potem liczona jest średnia ważona z wag suwaków.

| Pojęcie | Znaczenie |
| --- | --- |
| GLEC Framework | międzynarodowa metodyka liczenia emisji w logistyce, zgodna z ISO 14083 |
| tkm (tonokilometr) | jedna tona przewieziona o jeden kilometr |
| WTW | emisja od wydobycia paliwa do przejechania kilometra |
| Zakres 3, kategoria 4 | emisje z transportu zakupionego od dostawców, raportowane w ESG |
| KOBiZE | krajowy wskaźnik emisji energii elektrycznej w Polsce |

## 9. Co jest w którym pliku

| Plik | Do czego służy |
| --- | --- |
| `app.py` | interfejs: zakładki, formularz, tabele, wykresy |
| `trasaco2\model.py` | cała logika: warianty, ocena, CSV, scenariusz |
| `trasaco2\data\parametry.csv` | współczynniki i parametry ze źródłami |
| `trasaco2\routing.py` | odległości z map (OSRM, OpenRailRouting, Nominatim) |
| `trasaco2\report.py` | raporty PDF i Word, szkic ESG |
| `trasaco2\styl.py` | wygląd aplikacji |
| `walidacja\porownaj.py` | porównanie z EcoTransIT |
| `testy\` | testy automatyczne |
| `dokumentacja\` | metodyka, instrukcja, karta projektu, scenariusz prezentacji |
| `uruchom.bat`, `zbuduj_instalator.py` | uruchamianie i budowa instalatora |
| `dokumentacja\zbuduj_podrecznik.py` | robi PDF tego podręcznika (uruchom po każdej zmianie) |

Po każdej zmianie w kodzie lub w `parametry.csv` uruchom testy: `python -m pytest` (szybko, bez przeglądarek) albo `python testy/uruchom_testy.py` (wszystko, ok. 3 min, z testami w przeglądarkach; wymaga Node.js i Edge, opcja `--bez-przegladarki` je pomija).

## 10. Zadania dla zespołu

1. **Ścieżka obliczeń.** Prześledź w `trasaco2\model.py` funkcję `oblicz_warianty` i narysuj schemat: dane zlecenia, odległość, masa rozliczeniowa, współczynnik, CO₂e, koszt, czas.
2. **Rachunek ręczny.** Wpisz w formularzu 20 t, 700 km, klasę „Zestaw 34–40 t” i porównaj CO₂e wariantu drogowego z rachunkiem z punktu 8 (1 414 kg). Zaznacz bocznice po obu stronach i sprawdź, czy kolej daje 272 kg, a po zmianie trakcji na „elektryczna” 161 kg. Jeśli wynik się różni, znajdź przyczynę.
3. **Porównanie z EcoTransIT.** Dla sześciu tras z `walidacja\trasy_do_porownania.csv` policz w EcoTransIT przewóz drogowy i kolejowy, wpisz jego odległości i wyniki do arkusza i uruchom `python walidacja/porownaj.py`. Opiszcie odchylenia i ich możliwe przyczyny.
4. **Stawki przewoźników.** Zbierzcie co najmniej trzy oferty i zastąpcie wartości PRZYKŁAD (`koszt_road`, `koszt_rail`, `predkosc_jazdy_road`, `predkosc_rail`): wpiszcie je w sekcji **Własne stawki i czasy** albo na stałe w `parametry.csv`. Zapiszcie źródło każdej oferty.
5. **Wrażliwość na wagi.** Dla przykładu Gdańsk – Wrocław zapiszcie rekomendację przy pięciu ustawieniach wag. Znajdźcie ustawienie, przy którym rekomendacja się zmienia, i wyjaśnijcie dlaczego.
6. **Granice modelu.** Znajdźcie zlecenie (krótka trasa, mała masa, brak bocznicy), przy którym rekomendacja może wprowadzać w błąd. Opiszcie je w trzech zdaniach.
7. **Scenariusz dla firmy.** Ułóżcie plik z co najmniej 20 zleceniami, wczytajcie go i sprawdźcie, o ile spadnie CO₂e po zmianie środka transportu dla tras od 300 km. Pamiętajcie, że wynik kosztu i czasu zależy od wartości PRZYKŁAD.
8. **Prezentacja.** Przećwiczcie `dokumentacja\scenariusz_prezentacji.md` z zegarem. Każdy przygotowuje odpowiedź na pytanie: „Co w projekcie zrobiłeś?”.

## 11. Gdy coś nie działa

| Problem | Rozwiązanie |
| --- | --- |
| Windows blokuje plik `.bat` | „Więcej informacji” → „Uruchom mimo to” |
| Instalacja się nie udała | Sprawdź internet i uruchom plik ponownie; przy błędzie długiej ścieżki przenieś folder np. do `C:\TrasaCO2` |
| Strona się nie otwiera | Wpisz w przeglądarce adres z czarnego okna (zwykle `http://localhost:8501`) |
| „Brak połączenia z serwerem” | Czarne okno zostało zamknięte albo zniknęła sieć; uruchom program ponownie |
| Przycisk mapy nie działa | Brak internetu albo serwer map niedostępny; wpisz odległości ręcznie. „Pokaż przykład” działa bez sieci |
| Brak odległości kolejowej | Mapa nie znalazła toru albo wynik był nieprawdopodobny; wpisz ją ręcznie (0 = jak drogowa) |
| Błąd w CSV | Przeczytaj komunikat z numerem wiersza; sprawdź kodowanie, separator i kolumny wymagane |
| Zmiany w kodzie nie widać | Używasz zainstalowanej kopii z `%LOCALAPPDATA%`; uruchom `uruchom.bat` z folderu projektu |
| Test nie przechodzi po zmianie parametru | Testy pilnują spójności dokumentów z kodem; przeczytaj komunikat i popraw dokument albo kod |

## 12. Pytania, które może zadać komisja

- **Skąd są współczynniki?** Z GLEC Framework v3.1, odczytane z oryginału; polski miks energii dla kolei z urzędowego wskaźnika (rozporządzenie MKiŚ), stawki e-TOLL z Monitora Polskiego. Każdy parametr ma w programie źródło i status.
- **Czy wynik jest dokładny?** To szacunek na wartościach domyślnych, a nie certyfikat. Odległości z map są przybliżeniem trasy.
- **Co jest przykładowe?** Koszty, prędkości i czasy obsługi (status PRZYKŁAD). Planujemy zastąpić je stawkami przewoźników.
- **Czy porównaliście wynik z innym kalkulatorem?** Odpowiedz zgodnie z prawdą: jeśli zadanie 3 nie jest wykonane, powiedz, że to następny krok i że narzędzie do niego jest gotowe.
- **Czy liczycie polski prąd?** Tak, domyślnie (trakcja „elektryczna (Polska, CO₂e)”). To szacunek, bo rozporządzenie nie określa, co dokładnie obejmuje wskaźnik.
- **Od kiedy kolej się opłaca?** Zależy od zlecenia: próg opłacalności liczy model. Wynik zależy od przykładowych stawek.
- **Czy HVO naprawdę daje taki spadek?** To szacunek z danych brytyjskich (Defra 2026), a wynik mocno zależy od surowca.
- **Dlaczego lot wypada najgorzej?** Ma wielokrotnie wyższy współczynnik na tonokilometr niż kolej czy statek.
- **Czy wagi nie ustawiają wyniku po Waszej myśli?** Wagi zmieniają tylko rekomendację, a nie same liczby CO₂e, kosztu i czasu. Można to pokazać na żywo.
- **Czy korzystaliście z pomocy?** Odpowiedz zgodnie z prawdą i z wymaganiami organizatora: opiekun, eksperci i narzędzia AI. Każdy musi umieć wyjaśnić swoją część projektu.
