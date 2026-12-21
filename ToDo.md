# ToDo

## Funkcje

- Transport samochodowy jest teraz na pierwszym miejscu; paliwo diesel i elektryczny są w modelu (pole `paliwo_drogowe`). Do zrobienia: norma Euro i paliwa LNG/CNG/HVO (GLEC nie podaje wartości dla Euro, potrzebne źródło, np. Module 1 ze współczynnikami paliw, Defra lub HBEFA), puste przebiegi, opłaty drogowe e-TOLL i czas pracy kierowcy (przerwy), bo to one decydują o koszcie i czasie w Polsce. Raport PDF i import CSV też mogłyby zaczynać od wyniku drogowego.
- Warianty lotniczy, wodny śródlądowy i morski są w modelu (dostępność z pól użytkownika, typ statku i rodzaj lotu do wyboru). Do zrobienia: odległość lotnicza jest po linii prostej między miejscowościami (przycisk z mapy), a powinna być między lotniskami cargo; odległości wodne z danych o drogach wodnych; lista lotnisk cargo i portów; koszty i czasy z ofert (PRZYKŁAD); konwoje pchane z Table 2 (dotyczą USA, pominięte). Wariant morski jest w modelu tylko dla kontenerowca (średnia branży) i masowców: dodać tankowce, drobnicowce, ro-ro (Table 13, s. 105-108) i szlaki kontenerowe (Table 14-15, s. 109-110, np. Trans-Suez, Europa-Azja), odległości portowe (tabela Gdańsk/Gdynia/Szczecin i porty UE) oraz przeliczenie TEU z rzeczywistej masy.
- Próg „kolej opłaca się od 300 km" (`min_km_kolej`) to wartość orientacyjna ze statusem PRZYKŁAD. Ustalić z doświadczenia lub danych przewoźników.
- Pozostałe angielskie elementy Streamlit: komunikat „No results" w listach wyboru i menu kontekstowe tabel rysowanych na canvas (poza kontrolą CSS). Rozwiązanie wymaga własnego komponentu.
- Zapis historii zleceń i raportów (baza), potrzebny przy kontach użytkowników.
- Routing działa (droga: OSRM, tory: OpenRailRouting, geokodowanie: Nominatim; wszystko publiczne, darmowe serwery bez gwarancji dostępności i z zasadą rozsądnego użycia, Nominatim 1 zapytanie/s). Przy sprzedaży przejść na własne instancje lub płatnego dostawcę (np. OpenRouteService), a do tego czasu nie używać routingu przy imporcie CSV. Test na żywo: `TRASACO2_SIEC=1 python -m pytest testy/test_routing_na_zywo.py`.
- Trasa kolejowa jest między głównymi stacjami pasażerskimi, a towary jadą z terminali i bocznic poza centrum. Dla dokładniejszego wyniku dodać wybór terminala intermodalnego (lista terminali w Polsce z OSM `railway=...` lub własna) i wyszukiwanie po adresie bocznicy.
- Klasy pojazdu (GLEC Table 8) zmieniają tylko emisje CO₂. Koszt (`koszt_road`) i prędkość (`predkosc_road`) są jedne dla wszystkich klas, a mniejsze ciężarówki kosztują więcej za tkm. Dodać stawki kosztu per klasa po zebraniu ofert przewoźników. Automatyczny dobór klasy z masy działa, ale ładowności klas (3, 6, 11, 15, 20, 24 t w `LADOWNOSC_KLASY_T` w `model.py`) to moje przybliżenie, nie dane GLEC: zweryfikować z przewoźnikiem lub danymi DMC pojazdów. W tabeli GLEC są też warianty CNG, LNG i kontener (inne wartości), których aplikacja nie ma. Napęd elektryczny jest w modelu (Table 11 × 0,553 kg/kWh, `kwh_road_el_*` w `parametry.csv`, status SZACUNEK): sprawdzić w oryginale GLEC mapowanie przedziałów (brak 20–26 t, przyjęto wartość 12–20 t; zestawy 34–40 t dostały wartość sztywnych 26–40 t), dodać emisje upstream sieci (WTW), koszt i czas elektryka (koszt ładowania, zasięg i postoje na ładowanie) oraz klasę elektryczną w automatycznym doborze.
- Routing dla importu CSV (km_drogowe puste): wymagałoby wielu zapytań, więc potrzebna własna instancja OSRM i geokoder, zgodnie z limitami.

## Wiarygodność i dane

- Porównać wyniki z EcoTransIT na 5-6 trasach: arkusz `walidacja/trasy_do_porownania.csv` i skrypt `python walidacja/porownaj.py` są gotowe, brakuje wpisania wyników z EcoTransIT (to formularz w przeglądarce, bez API). Użyć kilometrów podanych przez EcoTransIT. Odchylenia wpisać do dokumentacji.
- Polski miks kolei elektrycznej jest dolnym oszacowaniem: wskaźnik KOBiZE 553 kg CO₂/MWh (zweryfikowany w oryginale za 2024 r., Tabela 2 na s. 5) obejmuje tylko CO₂ ze spalania, a GLEC liczy WTW (z emisjami upstream: wydobycie i transport paliw, CH₄, N₂O). Znaleźć współczynnik WTW dla polskiej sieci (np. z GLEC Module 1, EEA lub bazy lifecycle) i użyć go zamiast skalowania części „wytwarzanie”. Adres publikacji KOBiZE: `dokumenty.kobize.pl/web/dane_analizy/wskazniki_EEE/Wskazniki_emisyjnosci_energii_elektrycznej_2024.pdf` (stare linki z wyszukiwarki zwracają „Nie znaleziono”, aktualne trzeba brać ze strony kobize.pl, zakładka Dane i wskaźniki). Co roku sprawdzić nowe wydanie.
- Zastąpić parametry ze statusem PRZYKŁAD (koszty, prędkości, czasy, dowóz, gęstość) stawkami z ofert przewoźników.

- Chłodnia: opcja dodaje +12% CO₂ drogi i kolei oraz (opcjonalnie) wyciek czynnika z agregatu naczepy (godziny pracy w roku to PRZYKŁAD). Brakuje: wycieku dla agregatów kontenerów kolejowych, lotniczych i morskich, podwyżki 15% dla vanów do 3,5 t (aplikacja nie ma klas poniżej 3,5 t, a GLEC Table 8 nie ma wartości dla dieslowego vana, tylko elektryczny 1,2 kWh/tkm w Table 10 na s. 101, więc potrzebne inne źródło, np. Defra), samochodowej klimatyzacji (1,5 kg, 15% rocznie), kosztu i czasu chłodni (stawki przewoźników) oraz osobnych parametrów chłodni dla kolei. Ładunki dobierać po kodzie towaru (np. NST) przy imporcie z systemów klienta.

## Testy

- Niestabilny test (2026-12-14): w Edge A raz nie pojawiły się przyciski po imporcie CSV (limit 15–90 s), przy powtórce zielono. Prawdopodobnie obciążenie (równolegle pytest tworzy dwa środowiska `.venv` w testach instalatora). Jeśli się powtórzy, czekać na koniec przeliczenia zamiast na sztywny limit albo przenieść testy instalatora poza część równoległą.
- Firefox (`testy/firefox.js`) sprawdza układ 320–1920 px, konsolę, bocznice, CSV, PDF, XSS, kontrast WCAG AA, klawiaturę (fokus, brak pułapki) i cele dotykowe 44 px (320 px). Test dużej czcionki (preferencja Firefoksa 32 px, 320 i 1280 px) i `prefers-reduced-motion` też są (`TRASACO2_PELNY=1 python testy/uruchom_testy.py` pokazuje pełny log przeglądarek). Firefox pobierany przez Playwright nie ma weryfikacji sumy kontrolnej po naszej stronie, a Safari/WebKit i prawdziwe telefony nie były testowane.
- Pełny zestaw trwa ok. 90 s (pytest, Edge w dwóch procesach i Firefox równolegle, każdy z własnym serwerem). Przy kolejnych testach nadal pilnować wyścigów czasowych (oczekiwanie na elementy zamiast stałych pauz) i, jeśli zestaw urośnie, podzielić Firefoksa albo test B dalej.
- Cele dotykowe 44 px wymuszają CSS (`app.py`) na przyciskach, polach i suwakach Streamlit. Po każdej aktualizacji Streamlit uruchomić testy: selektory `data-testid` i klasy mogą się zmienić. Anchor linki nagłówków i menu eksportu wykresu są ukryte, bo mają 16 i 26 px.
- Test `prefers-reduced-motion` sprawdza tylko animacje i przejścia CSS. Ruch sterowany z JavaScript (przewijanie tabel danych, animacje wykresu Vega przy zmianie danych) nie jest pokryty. Obejrzeć ręcznie z włączoną opcją „Animacje” wyłączoną w systemie.
- Test dużej czcionki zmienia domyślny rozmiar czcionki Edge (profil tymczasowy). Nie pokrywa powiększenia strony (Ctrl +), skalowania tekstu w Windows ani minimalnego rozmiaru czcionki.
- Test kontrastu nie obejmuje tekstu rysowanego na canvas (komórki tabel danych) ani pseudo-elementów `::before` (polskie napisy pola pliku dostają kolor po elemencie nadrzędnym). Sprawdzić ręcznie lub dodać obliczanie kontrastu z zrzutów.
- Poprawki kontrastu i fokusu opierają się na `prefers-color-scheme` i motywie z `.streamlit/config.toml`. Jeśli kiedyś pojawi się przełącznik motywu w aplikacji, trzeba je przenieść na klasę motywu i powtórzyć test.
- Zrzuty Streamlit przy pełnej stronie obcinają się do wysokości okna (przewija się wewnętrzny kontener). Do oględzin dolnej części (wykres, przyciski PDF) przewijać `stMain`.
- Test wolnego łącza (400 kb/s, 400 ms, 375 px) przechodzi, a po utracie połączenia pojawia się własny baner „Brak połączenia” (sprawdzany w Edge, znika po powrocie sieci). Nie testowano innych przeglądarek ani sytuacji, gdy serwer działa, ale zerwane jest tylko połączenie WebSocket.
- Test XSS (`przegladarka.js`) sprawdza pola Skąd, Dokąd, Klient i CSV: brak dialogów i wstrzykniętych elementów. Nie obejmuje tekstu w wykresie Vega ani PDF otwieranego w przeglądarce.
- Import CSV jest utwardzony i pokryty `testy/test_csv.py` (kodowania, separatory, limity, błędy po polsku, formuły w eksporcie). Obsługiwane kodowania: UTF-8, cp1250 i UTF-16 z BOM (Excel „Tekst Unicode”). Nie sprawdzono UTF-16 bez BOM ani innych stron kodowych oraz ręcznego wczytania dużego pliku w przeglądarce.
- Raporty PDF (pojedynczy, zbiorczy, podsumowanie dla komisji) obejrzano jako obraz strony 1 w jednym przykładzie (poprawiono tabelę wariantów i nagłówki). Nie oglądano dalszych stron (źródła parametrów), raportów z długimi nazwami miejscowości ani z wieloma zleceniami, PDF-ów w czytniku na telefonie ani aplikacji na szerokościach 320–768 px w dolnej części strony.

- Oprawa graficzna (`styl.py`): liczniki w kartach wyników używają CSS `@property` (Chrome, Edge, Firefox 128+, Safari 16.4+). Starsze przeglądarki pokażą od razu wartość końcową, ale nie sprawdzono Safari ani telefonów. Animacje (scena z ciężarówką i pociągiem, wejście elementów) obejrzano tylko na zrzutach, nie jako ruch.
- Własne ikony i logo (pliki `favicon`, nazwa produktu) po wyborze nazwy i domeny.

## Konkurs

- Repo jest publiczne od 2026-12-14, a regulamin wymaga pracy niepublikowanej wcześniej. Przed zgłoszeniem zapytać organizatora, czy publiczne repozytorium się liczy, albo wrócić do prywatnego (link do pobrania przestanie wtedy działać). Publiczne są też robocze dokumenty, `ToDo.md` i podręcznik (w metadanych PDF jest imię i nazwisko autora).
- Projekt jest teraz przygotowywany na konkurs: ma zainteresować i zadowolić komisję. Część biznesowa (licencje, RODO, płatności, hosting, regulamin) jest odłożona na później, projekty dokumentów prawnych są w `dokumentacja/` i nie są pokazywane w aplikacji.
- Konkurs to „Razem do zawodu” (Regionalna Izba Gospodarcza Pomorza, projekt „Regionalne wsparcie rozwoju szkolnictwa zawodowego”, Pomorskie). Przeczytano regulamin edycji Energetyka 2024/25 (`edukacja.pomorskie.eu`, plik `Regulamin-konkursu_2024_Energetyka.pdf`); regulaminu edycji w branży Transport, logistyka i magazynowanie (TSL) nie znaleziono, więc ustalić u autora: branża, rok edycji, terminy i czy kryteria są takie same.
- Zasady z regulaminu Energetyka: zespoły 3–5 uczniów technikum lub branżowej szkoły I stopnia, projekt oryginalny i niepublikowany wcześniej, rozwiązanie problemu branży metodą projektu edukacyjnego, praca samodzielna (dozwolona opieka nauczyciela lub eksperta), oświadczenia o prawach autorskich. Etapy: karta zgłoszeniowa, Karta Projektu (cele, opis, realizacja, analiza ryzyka, sposób prezentacji), ocena karty (kryteria 0/1: wpisuje się w branżę, dotyczy rzeczywistych problemów, rozwija samodzielność uczniów, jest realny), szkolenie z wystąpień, prezentacja przed komisją (10–15 min plus do 10 min pytań).
- Punktacja prezentacji (maks. 40 pkt): struktura i język przedmiotowy 0–5, nowoczesne technologie ICT 0–5, staranność i estetyka 0–5, kreatywność i wielostronne ujęcie (różne analizy i źródła) 0–5, ocena merytoryczna efektu 0–10, zaangażowanie wszystkich członków zespołu 0–5, dotrzymanie czasu 0–5.
- Roboczy szkic Karty Projektu (`dokumentacja/karta_projektu.md`) i scenariusza prezentacji na 10–15 min z pytaniami komisji (`dokumentacja/scenariusz_prezentacji.md`) są gotowe, pisane wg układu z regulaminu Energetyka. Do zrobienia: uzupełnić pola w nawiasach (zespół, szkoła, role), porównać z regulaminem właściwej edycji, napisać własnymi słowami, przećwiczyć z zegarem, nagrać krótki film pokazowy i zrobić zrzuty ekranu jako plan B, sprawdzić oświadczenie o prawach autorskich do fontów (`trasaco2/fonts/`) i danych.
- Uwaga: regulamin wymaga samodzielnej pracy zespołu. Zespół musi rozumieć i umieć obronić każdy element (metodykę, źródła, kod), a udział asystenta AI i ewentualnie mentora należy ujawnić zgodnie z wymaganiami organizatora.

## Wydanie

- `TrasaCO2.bat` (jeden plik z projektem w środku): sprawdzić na czystym komputerze bez Pythona (samo działanie instalatora Pythona, komunikat SmartScreen i reakcja antywirusa innego niż Defender nie były testowane; wersja i suma kontrolna Pythona są wpisane na stałe w `uruchom.bat`, więc co jakiś czas je zaktualizować).
- Hosting aplikacji Streamlit (Streamlit Community Cloud lub własny serwer) i domena.

## Sprzedaż i monetyzacja

- Model płatności: abonament dla małych firm, licencja jednorazowa lub pakiet dla szkół i konkursów.
- Konta i logowanie, ewentualnie licencje szkolne.
- Ochrona przed kopiowaniem: wersja WWW z kontem jest łatwiejsza do ochrony niż pliki.
- Regulamin i polityka prywatności (RODO): projekty są w `dokumentacja/polityka_prywatnosci.md` i `dokumentacja/regulamin.md` (widoczne w zakładce „Pomoc”, test `testy/test_dokumenty_prawne.py` pilnuje zgodności z kodem: usługi map, brak zapisu danych). Do zrobienia: wpisać dane operatora i dostawcy hostingu, uzgodnić podstawy prawne, okresy dzienników, cookies i odpowiedzialność z prawnikiem, dopisać konta, płatności i warunki odpłatne po wyborze modelu. Zdecydować, czy dane z CSV mogą być w ogóle zapisywane (obecnie nie są).
- Nazwa i domena: wybrać (propozycje: TransCO₂, Tonokilometr), sprawdzić zajętość nazwy, domeny i znaku towarowego.
- Sklep Google Play, jeśli powstanie wersja mobilna (jedna baza kodu dla WWW i aplikacji).
- Wsparcie klienta: adres e-mail, FAQ.

## Dokumentacja

- Dokumenty w `dokumentacja/` (metodyka, instrukcja) są napisane przeze mnie na podstawie kodu i widoczne w zakładce „Pomoc”. Dać je do przeglądu osobie z branży logistycznej. Wersja dla klienta w PDF.
- Zastrzeżenie w raporcie ma zdanie o braku odpowiedzialności autora: przed sprzedażą uzgodnić brzmienie z prawnikiem i spójnie z regulaminem.

## Pomysły

- Odpowiedniki emisji (`trasaco2/data/odpowiedniki.csv`): potwierdzić współczynnik pochłaniania drzewa (22 kg CO₂/rok, zakres 10-40) w źródle pierwotnym, dodać lot krótkodystansowy (Defra 2026, arkusz lotów nie został jeszcze odnaleziony) i współczynniki dla polskich aut/kolei zamiast brytyjskich.
- Szkic ESG (`szablon_esg_md` w `report.py`) ma eksport do Markdown i Word (`markdown_do_docx`, własny zapis bez bibliotek, sprawdzony tylko jako poprawny XML/ZIP, nie otwarty w Wordzie ani LibreOffice: otworzyć i obejrzeć). Dodać dopasowanie do ESRS E1 po konsultacji z doradcą ESG; sprawdzić, czy sformułowania o metodyce nie sugerują zgodności z ISO 14083 (obecnie tego nie twierdzą).
