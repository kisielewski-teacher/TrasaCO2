# Porównanie z EcoTransIT World: instrukcja krok po kroku

Cel: sprawdzić, jak bardzo nasze wyniki CO₂e różnią się od uznanego narzędzia, i wpisać odchylenia do dokumentacji.
EcoTransIT World (<https://www.ecotransit.org>) to formularz w przeglądarce bez publicznego API, więc porównanie robi się ręcznie.
Nie automatyzujemy zapytań do serwisu (mogłoby to naruszać jego regulamin).

## Co zrobić (ok. 20 minut)

1. Otwórz EcoTransIT World i wybierz kalkulator towarowy (Calculation).
2. Dla każdej z 6 tras z arkusza `trasy_do_porownania.csv` policz dwa przewozy o masie **20 t**: drogowy i kolejowy (dwa osobne obliczenia).
3. Ustawienia dobierz możliwie blisko naszych założeń (nazwy opcji w serwisie mogą się różnić, wybierz najbliższy odpowiednik):
   - **Droga:** ciężarówka o największej ładowności (odpowiednik zestawu 34–40 t), norma Euro VI, domyślne wykorzystanie ładowności i domyślne puste przebiegi (nasz współczynnik GLEC zakłada 60% załadowania i 17% pustych przebiegów).
   - **Kolej:** pociąg elektryczny, domyślny skład i wykorzystanie (nasz współczynnik zakłada 60% załadowania i 33% pustych przebiegów). Zapisz osobno wynik dla trakcji elektrycznej i, jeśli chcesz, spalinowej.
   - **Zakres emisji:** wybierz ujęcie **WTW** (Well-to-Wheel, od wydobycia paliwa do koła), takie jak nasze. Wpisuj **CO₂e (kg)**, a nie samo CO₂.
   - **Ładunek:** towar ogólny (średni), bez chłodni.
4. W arkuszu `trasy_do_porownania.csv` wpisz dla każdej trasy:
   - `km_drogowe` i `km_kolejowe`: **kilometry, które podał EcoTransIT** (nie nasze). Dzięki temu różnica wynika ze współczynników, a nie z długości tras,
   - `ecotransit_drogowy_kg` i `ecotransit_kolejowy_kg`: wyniki CO₂e w kg.
5. Uruchom porównanie dla wszystkich trakcji naraz:

```
python walidacja/porownaj.py --trakcja wszystkie
```

6. Wpisz średnie i największe odchylenia do dokumentacji (zakładka „Źródła i walidacja”, `dokumentacja/metodyka.md`) oraz do `ToDo.md`, jeśli któraś trasa odbiega mocno (np. ponad 30%) i trzeba wyjaśnić dlaczego.

## Jak czytać wynik

- Nasz współczynnik drogowy to jedna wartość GLEC dla zestawu 34–40 t (101 g CO₂e/tkm). EcoTransIT liczy zużycie paliwa z modelu zależnego od trasy (nachylenia, kraj), więc odchylenia rzędu kilkunastu procent są normalne.
- Dla kolei EcoTransIT stosuje krajowy miks energii elektrycznej wzdłuż trasy. Najbliższe są trakcje „elektryczna (Polska)” (dolne oszacowanie, KOBiZE) i „elektryczna (Polska, CO₂e)”. Średnia UE („elektryczna”) powinna wyjść niższa niż w EcoTransIT dla Polski.
- Wartość referencyjna to EcoTransIT, ale to też model, a nie pomiar. Odchylenie nie znaczy, że któraś strona się myli: pokazuje rząd wielkości niepewności.

## Nasze wyniki do porównania (masa 20 t, odległości z naszego routingu)

Odległości z OSRM i OpenRailRouting (stan na 2026-12-21; kolej między głównymi stacjami miejscowości). Wyniki w kg CO₂e dla zestawu 34–40 t i średniego ładunku kolejowego.
Do arkusza wpisz kilometry z EcoTransIT, a poniższą tabelę traktuj tylko jako punkt odniesienia dla rzędu wielkości.

| Trasa | km drogą | km koleją | Nasz drogowy | Kolej: UE | Kolej: PL (KOBiZE) | Kolej: PL (CO₂e) | Kolej: spalinowa |
|---|---|---|---|---|---|---|---|
| Słupsk – Katowice | 653 | 622 | 1319 | 143 | 218 | 241 | 382 |
| Gdańsk – Wrocław | 494 | 476 | 998 | 109 | 167 | 185 | 292 |
| Poznań – Kraków | 472 | 428 | 953 | 98 | 150 | 166 | 263 |
| Warszawa – Gdynia | 377 | 348 | 762 | 80 | 122 | 135 | 214 |
| Szczecin – Katowice | 571 | 561 | 1153 | 129 | 196 | 218 | 344 |
| Łódź – Rzeszów | 448 | 438 | 905 | 101 | 153 | 170 | 269 |
