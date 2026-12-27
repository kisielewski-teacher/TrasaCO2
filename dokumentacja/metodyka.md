# Metodyka obliczeń

Kalkulator szacuje emisję CO₂e, koszt i czas dostawy dla czterech wariantów transportu. Wynik jest **estymacją** na podstawie domyślnych współczynników, a nie pomiarem ani certyfikatem emisji.

## Podstawa

- Metodyka: GLEC Framework v3.1 (Smart Freight Centre, 2024), zgodny z normą ISO 14083.
- Emisja liczona jako WTW (well-to-wheel): spalanie paliwa oraz jego wytworzenie i dostarczenie (upstream).
- Jednostka: kg CO₂e (ekwiwalent dwutlenku węgla).
- Współczynniki są w `trasaco2/data/parametry.csv` wraz ze źródłem (tabela i strona oryginału), rokiem, założeniami i statusem.

## Wzór podstawowy

Emisja = masa [t] × odległość [km] × współczynnik [kg CO₂e/tkm].

Przykład: 20 t na 700 km zestawem 34–40 t: 20 × 700 × 0,101 = 1414 kg CO₂e. Koleją elektryczną (średnia UE): 20 × 700 × 0,0115 = 161 kg CO₂e.

## Warianty

| Wariant | Co obejmuje | Współczynnik kolei |
| --- | --- | --- |
| Drogowy | cała trasa samochodem | nie dotyczy |
| Kolejowy | cała trasa koleją, od bocznicy do bocznicy (wymaga bocznic u nadawcy i odbiorcy) | średni ładunek lub kontener (wybór) |
| Kolej z dowozem | jeden dowóz drogowy, jeden przeładunek, kolej (wymaga bocznicy po jednej stronie) | średni ładunek lub kontener (wybór) |
| Intermodalny | dowóz po obu stronach, dwa przeładunki, kolej | kontenery |

- Dowóz do terminalu to domyślnie `dowoz_km` (50 km) po każdej stronie, liczony współczynnikiem wybranej klasy pojazdu. Można go podać osobno dla nadawcy i odbiorcy (`dowoz_nadawca_km`, `dowoz_odbiorca_km`). W formularzu wystarczy wpisać miejscowość terminala nadawcy i odbiorcy: aplikacja policzy dowóz po drogach (OSRM) i kolej między stacjami miejscowości terminali (to nadal stacje pasażerskie w tych miejscowościach, nie sam terminal). W wariancie „Kolej z dowozem” liczony jest dowóz tylko po stronie bez bocznicy.
- Przeładunek: 1,3 kg CO₂e na tonę za jedną operację (GLEC Table 3).
- Odległość kolejowa: jeśli nie podano, przyjmowana jest równa drogowej.

## Warianty lotniczy i wodny śródlądowy

Oba warianty są niedostępne, dopóki użytkownik nie zaznaczy „Lotnisko cargo przy nadawcy i odbiorcy” albo „Droga wodna przy nadawcy i odbiorcy” (w CSV kolumny `lotnisko` i `droga_wodna`). Każdy liczy dowóz drogowy po obu stronach (`dowoz_km`), przeładunek po obu stronach i część główną: przelot albo żeglugę. Współczynniki WTW z GLEC v3.1: lotniczy (Table 1, s. 93, ładunek o nieznanym sposobie przewozu) 1,363 kg/tkm do 1500 km i 0,788 kg/tkm powyżej, z dodatkiem +95 km do odległości; wodny (Table 2, s. 94) domyślnie statek motorowy 85-110 m, 0,0214 kg/tkm. Odległość lotniczą i wodną najlepiej wpisać (`km_lotnicze`, `km_wodne`); gdy jest 0, przyjmowany jest mnożnik odległości drogowej (`wsp_lot` 0,85 i `wsp_woda` 1,3, oba PRZYKŁAD). Koszt, prędkość i czas obsługi są przykładowe. Podwyżka chłodni (+12%) dotyczy tu tylko dowozu drogowego, bo GLEC podaje ją dla drogi i kolei. Typ statku (8 pozycji z Table 2, bez konwojów pchanych dla USA) i rodzaj przewozu lotniczego (frachtowiec, luk pasażerski, nieznany) wybiera użytkownik; w CSV kolumny `statek` i `rodzaj_lotu` (puste = wartość domyślna).

## Wariant morski

Niedostępny, dopóki użytkownik nie zaznaczy „Port morski przy nadawcy i odbiorcy” (CSV: `port_morski`). Liczy dowóz drogowy po obu stronach, przeładunek w portach i rejs (`km_morskie`; przy 0 przyjmowana jest odległość drogowa pomnożona przez `wsp_morze`, PRZYKŁAD, więc najlepiej wpisać najkrótszą trasę morską). Współczynniki WTW z GLEC v3.1: kontenerowiec, średnia branży (Table 14, s. 109) 72,7 g CO₂e na TEU-km, przeliczany na tkm przez masę ładunku na TEU (`t_na_teu`, PRZYKŁAD 10 t), albo masowce wg nośności (Table 13, s. 105, paliwo VLSFO, kolumna z 15% DAF). Nie uwzględniono tankowców, drobnicowców, ro-ro ani konkretnych szlaków (Table 14 ma wartości dla szlaków, np. Trans-Suez 46,8 g/TEU-km). Koszt, prędkość i czas obsługi w porcie są przykładowe.

## Współczynniki

- Droga: GLEC Table 8, diesel, średni ładunek (60% załadowania, 17% pustych przebiegów). Siedem klas pojazdu od 101 g/tkm (zestaw 34–40 t) do 335 g/tkm (sztywna 3,5–7,5 t). Domyślnie zestaw 34–40 t.
- Klasa „Automatycznie z masy” wybiera najmniejszą klasę, której orientacyjna ładowność wystarcza na całą masę zlecenia: do 3 t sztywna 3,5–7,5 t, do 6 t 7,5–12 t, do 11 t 12–20 t, do 15 t 20–26 t, do 20 t 26–32 t, do 24 t zestaw do 34 t, powyżej zestaw 34–40 t. **Ładowności to przybliżenie inżynierskie, a nie dane GLEC** (do weryfikacji z przewoźnikiem). Masa większa niż jeden pojazd nie zmienia klasy, bo współczynnik jest liczony na tonokilometr.
- Kolej spalinowa: GLEC Table 4, 30,7 g/tkm (średni ładunek), 28,5 g/tkm (kontenery).
- Kolej elektryczna: GLEC Table 5, 11,5 g/tkm (średni ładunek), 10,7 g/tkm (kontenery); średni miks energii UE 2024.
- Rodzaj ładunku na kolei wybiera się w formularzu dla wariantów „Kolejowy” i „Kolej z dowozem”: średni (drobnicowy), kontener albo jeden z towarów z GLEC Table 4 i 5 (samochody, chemikalia, węgiel i stal, materiały budowlane, wyroby gotowe, zboża, ciągniki z naczepami na pociągu, same naczepy). Wartości są w `data/kolej_ladunki.csv`; dla każdego rodzaju liczone są trzy współczynniki: elektryczna (UE), elektryczna (miks Polski, szacunek tym samym wzorem co wyżej) i spalinowa. Wariant „Intermodalny” zawsze liczy kontener. Współczynniki GLEC dla towarów zakładają inne załadowanie i puste przebiegi (np. 100% i 50% dla chemikaliów), co jest podane w tabeli źródeł.
- Domyślną trakcją (w aplikacji, imporcie CSV i narzędziu walidacji) jest „elektryczna (Polska, CO₂e)”: przewozy liczymy w Polsce, więc średnia UE zaniżałaby emisje kolei. To nadal szacunek (zakres urzędowego wskaźnika nie jest określony).
- Kolej elektryczna z polskim miksem (trakcja „elektryczna (Polska)”): **szacunek własny**, skalowanie części „wytwarzanie” proporcją 553 kg/MWh (KOBiZE, dane za 2024) do 356,4 g/kWh (średnia UE z GLEC). Wskaźnik KOBiZE obejmuje tylko CO₂ ze spalania, więc wynik jest dolnym oszacowaniem.
- Trakcja „elektryczna (Polska, CO₂e)”: to samo skalowanie, ale z urzędowym wskaźnikiem emisji gazów cieplarnianych dla energii elektrycznej w 2025 r., 171,3 gCO₂eq/MJ czyli 616,68 kg/MWh (rozporządzenie Ministra Klimatu i Środowiska z 24.09.2024, Dz.U. 2024 poz. 1439; przeczytane w tekście aktu). Wskaźnik jest w ekwiwalencie CO₂e (nie tylko CO₂), ale **akt nie określa jego zakresu** (emisje upstream i straty przesyłu), więc nadal jest to szacunek, a nie pełne WTW. Dla kolei daje ok. 0,0194 kg CO₂e/tkm zamiast 0,0175. Wartości na rok 2026 nie znaleziono. Dla elektrycznych ciężarówek aplikacja nadal używa wskaźnika KOBiZE.

## Kontrolowana temperatura (chłodnia)

Opcja „Transport w kontrolowanej temperaturze” mnoży współczynniki CO₂e drogi i kolei przez 1,12 (GLEC v3.1: kolej s. 97, droga s. 104, pojazdy powyżej 3,5 t; dla vanów do 3,5 t GLEC podaje 15%, ale aplikacja ich nie obsługuje). Podwyżka obejmuje też dowóz i wariant intermodalny, a nie obejmuje przeładunku. **Nie uwzględnia emisji czynnika chłodniczego** (GLEC Module 3) ani większego kosztu i czasu: te wartości zostają bez zmian.


Opcjonalnie można doliczyć wyciek czynnika chłodniczego z agregatu naczepy (GLEC Module 3: Table 1, s. 111 i Table 2, s. 112): ładunek 5,5 kg, wyciek 32,5% rocznie, GWP100 (AR6) wybranego czynnika (R-404A, R-452A, R-449A, R-448A, R-134a, R-744). Roczny wyciek jest rozkładany na godziny jazdy drogowej przez `godz_chlodni_rok` (PRZYKŁAD, 4000 h), bo GLEC nie podaje takiego przeliczenia. Wyciek dotyczy tylko części drogowej przewozu (agregaty kontenerów kolejowych, lotniczych i morskich nie są modelowane). Domyślnie czynnik jest pomijany (w CSV kolumna `czynnik_chlodniczy`).
## Odpowiedniki emisji

Aplikacja i raport PDF przeliczają emisję rekomendowanego wariantu na codzienne odpowiedniki: drzewa rosnące rok, kilometry autem benzynowym, litry benzyny, kWh z polskiej sieci, kilometry pociągiem i autokarem (na osobę). Współczynniki są w pliku `trasaco2/data/odpowiedniki.csv` ze źródłem i statusem. Auto, benzyna, pociąg i autokar pochodzą z UK DESNZ/Defra 2026 (dla Polski orientacyjnie), prąd z KOBiZE 2024 (553 kg CO₂/MWh), a wartość dla drzewa (22 kg CO₂e rocznie, zakres 10-40) jest orientacyjna i oznaczona DO WERYFIKACJI. To ilustracja skali, nie wynik pomiaru.

## Koszt i czas

- Koszt = masa rozliczeniowa × odległość × stawka za tkm (+ koszt przeładunku za tonę). Na kolei dochodzi stały koszt obsługi każdej użytej bocznicy (`koszt_bocznica`, 15 zł/t, PRZYKŁAD): dwa razy dla wariantu Kolejowy, raz dla Kolej z dowozem. Bez niego kolej wygrywałaby z drogą nawet na bardzo krótkiej trasie. Masa rozliczeniowa to większa z wartości: masa rzeczywista albo objętość × gęstość referencyjna (0,25 t/m³).
- Czas = odległość ÷ średnia prędkość handlowa (+ czas przeładunku). Dla drogi 50 km/h, dla kolei 25 km/h, przeładunek 12 h.
- Wszystkie stawki, prędkości i czasy mają status **PRZYKŁAD**: to wartości orientacyjne do zastąpienia ofertami przewoźników. Raport PDF zawiera o tym ostrzeżenie.

## Ocena i rekomendacja

1. Z oceny wykluczane są warianty niedostępne (brak bocznicy) oraz poza terminem.
2. Dla pozostałych CO₂e, koszt i czas są normalizowane do przedziału 0–1 w skali logarytmicznej: ocena kryterium to ln(wartość / najlepsza) / ln(najgorsza / najlepsza). Dzięki temu skrajny wariant (np. lotniczy, kilkanaście razy bardziej emisyjny) nie ściska różnic między pozostałymi, a ocena nie zależy od jednostek (PLN czy tysiące PLN).
3. Ocena = średnia ważona (wagi 0–10 z suwaków). Niższa wartość jest lepsza.
4. Rekomendacja to wariant z najniższą oceną.

## Ograniczenia

- Wartości domyślne, nie dane przewoźnika. Rzeczywista emisja zależy od taboru, załadowania i trasy.
- Paliwo drogowe: diesel (GLEC Table 8) albo elektryczny (GLEC Table 11, zużycie kWh/tkm razy polski wskaźnik sieci: domyślnie urzędowy CO₂e 0,61668 kg/kWh, ten sam co dla kolei (szacunek), do wyboru KOBiZE 0,553 kg/kWh, czyli tylko CO₂ ze spalania; dla klasy 20–26 t brak wartości w tabeli, przyjęto wartość klasy 12–20 t; dla zestawów przyjęto wartość 26–40 t sztywnych). CNG i LNG: wartości z GLEC Table 8 dla klas, które tabela podaje (CNG: sztywne 3,5–26 t i zestaw 34–40 t; LNG: sztywne 20–26 t i zestaw 34–40 t; dla zestawu 34–40 t na LNG to 102 g wobec 101 g dla diesla, więc bez oszczędności). Pozostałe klasy (w tym zestaw do 34 t): diesel tej klasy razy proporcja gaz/diesel z GLEC dla zestawu 34–40 t (CNG 98/101, LNG 102/101), czyli SZACUNEK. HVO: diesel razy stosunek WTW paliw z Defra/DESNZ 2026 (0,190 emisji diesla na kWh energii paliwa), bez biogenicznego CO₂; to też SZACUNEK, który nie uwzględnia surowca HVO. Wartości gazu nie obejmują biometanu. Norma Euro nie wpływa na emisje.
- Dla kolei nie ma rozróżnienia ładunków poza tymi z GLEC Table 4 i 5. Wartości GLEC dla towarów są średnimi europejskimi dla danej kategorii, nie danymi konkretnego przewoźnika.
- Klasa pojazdu zmienia emisje oraz koszt przewozu drogowego (mnożniki `mnoznik_koszt_*` względem zestawu 34–40 t, wartości PRZYKŁAD do zastąpienia stawkami przewoźników). Nie zmienia prędkości.
- Opłata e-TOLL jest doliczana do kosztu na każdym odcinku drogowym (wariant Drogowy i dowozy): stawki dla pojazdów powyżej 3,5 t z obwieszczeń Ministra Infrastruktury: 2026 (`data/etoll_2026.csv`, Monitor Polski 2025 poz. 1244) i 2027 (`data/etoll_2027.csv`, Monitor Polski 2026 poz. 1185; domyślnie 2027) zależą od klasy masy (do 12 t / od 12 t), normy Euro i kategorii drogi (A i S / GP i G). Opłata jest od pojazdu i kilometra, więc liczba pojazdów wynika z masy rozliczeniowej i orientacyjnej ładowności klasy. Udziały tras na drogach płatnych (`udzial_drog_as`, `udzial_drog_gpg`) to PRZYKŁAD. `koszt_road` traktujemy jako stawkę przewoźnika bez opłat drogowych. Pojazdy elektryczne płacą w modelu tak samo (możliwe zwolnienia nie są modelowane).
- Puste przebiegi w koszcie: domyślnie są w stawce przewoźnika (`koszt_road`). Opcja „Pusty powrót doliczony” dolicza na każdym odcinku drogowym tyle kilometrów powrotu, ile pojazd przejechał z ładunkiem: `koszt_pusty_km` (PRZYKŁAD, zł/km na pojazd) plus opłatę e-TOLL. Emisje CO₂e się nie zmieniają, bo współczynniki GLEC zawierają już średni udział pustych przebiegów (np. 17% dla zestawu 34–40 t). Czas dostawy się nie zmienia.
- Czas kolei (warianty Kolejowy, Kolej z dowozem, Intermodalny) = jazda przy `predkosc_rail` (25 km/h, średnia handlowa z postojami; PKP Cargo osiągał ok. 25,8 km/h w 2023 r. wg danych UTK cytowanych przez spidersweb.pl, źródło wtórne) plus jednorazowe oczekiwanie na odjazd pociągu `oczekiwanie_pociag_h` (24 h, PRZYKŁAD, bo pociągi jeżdżą wg rozkładu) plus przeładunki i dowozy. Koszt kolei to stawka `koszt_rail` za tkm (PRZYKŁAD); opłaty dostępu PKP PLK nie są liczone osobno, bo zależą od masy pociągu i kategorii linii.
- Własne stawki: sekcja „Własne stawki i czasy z ofert przewoźników” na dole strony zastępuje wartości PRZYKŁAD (koszty, prędkości, czasy przeładunku i oczekiwania, dowóz) liczbami użytkownika. Dotyczy obliczeń, importu CSV i raportów, a w tabeli źródeł i raporcie zmienione parametry mają status UŻYTKOWNIK.
- Czas przewozu drogowego (wariant Drogowy) = jazda przy `predkosc_jazdy_road` (70 km/h, PRZYKŁAD) plus przerwy i odpoczynek kierowcy wg rozp. (WE) 561/2006: 45 min po 4,5 h jazdy, 11 h odpoczynku po 9 h jazdy (jeden kierowca). Załoga dwuosobowa jedzie na zmianę bez przerw, z 9 h odpoczynku po 18 h jazdy (uproszczenie). Limity tygodniowe i dwutygodniowe, skrócone odpoczynki i dziesięciogodzinne dni nie są modelowane. Dowozy do terminali liczone są nadal przy `predkosc_road`. 
- Odległość drogowa z mapy (OpenStreetMap, OSRM) to trasa najkrótsza między środkami miejscowości.
- Odległość kolejowa z mapy (OpenRailRouting, profil „all_tracks”) to trasa po torach między głównymi stacjami miejscowości. Stację wybiera się spośród obiektów OpenStreetMap w promieniu 25 km od środka (stacja przed przystankiem, nazwa „główny/centralna/Hauptbahnhof” preferowana). To szacunek: nie uwzględnia dojazdu do terminala ani ograniczeń tras towarowych. Wynik poza przedziałem 0,5–2,5 × odległość drogowa jest odrzucany jako nieprawdopodobny.
- Próg opłacalności kolei nie jest stałą: aplikacja liczy z modelu, od ilu km drogowych wariant kolejowy jest tańszy, ma mniejsze CO₂e i jest szybszy niż drogowy (koszt i CO₂e są liniowe względem odległości, więc próg to miejsce zerowe różnicy; czas szuka się skanem co 10 km). Ostrzeżenie o krótkiej trasie używa progu kosztowego najtańszego dostępnego wariantu kolejowego. Wynik zależy od parametrów PRZYKŁAD (stawki, dowóz, przeładunek), więc jest wskazówką. Przy domyślnych parametrach intermodal jest tańszy dopiero od ok. 900 km, a emisyjnie lepszy od ok. 140 km.
- Wynik nie jest raportem zgodnym z ISO 14083 ani audytowanym raportem ESG.
