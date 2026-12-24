# Kalkulator śladu węglowego transportu: podsumowanie dla komisji

## Problem

Transport towarów to duże źródło emisji CO₂, a o środku transportu decydują zwykle tylko cena i termin. Brakuje prostego narzędzia, które pokaże obok siebie emisję, koszt i czas.

## Rozwiązanie

Podajesz tylko, skąd i dokąd jedzie towar oraz ile waży. Aplikacja pobiera odległości z darmowych map (drogowa i kolejowa), liczy emisję CO₂e, koszt i czas dla {{WARIANTY}} wariantów (drogowy, kolejowy, kolej z dowozem, intermodalny, lotniczy, wodny śródlądowy i morski) i rekomenduje najlepszy według wag ustawionych przez użytkownika.

## Co wyróżnia projekt

- **Wygoda:** odległości drogowe i kolejowe z map (OpenStreetMap, OSRM, OpenRailRouting); przycisk „Pokaż przykład”.
- **Wiarygodne dane:** współczynniki emisji pochodzą z międzynarodowej metodyki GLEC Framework v3.1 (wartości sprawdzone w oryginale). Dla kolei elektrycznej można wybrać średnią UE albo polski miks energii (KOBiZE, rozporządzenie MKiŚ); domyślnie (także w przykładzie) liczona jest średnia UE.
- **Przejrzystość:** {{PARAMETRY}} parametrów modelu ma wskazane źródło i status; {{ZWERYFIKOWANE}} z nich jest zweryfikowanych w oryginale, a {{PRZYKLADOWE}} to wartości przykładowe oznaczone jako PRZYKŁAD, widoczne w aplikacji i w raporcie.
- **Uczciwość:** ostrzeżenia o zbyt krótkiej trasie, braku bocznicy i przekroczonym terminie.
- **Realia przewozu drogowego:** paliwo (diesel, elektryczny, CNG, LNG, HVO), opłata e-TOLL wg stawek z obwieszczeń na 2026 i 2027 r., przerwy i odpoczynek kierowcy wg rozp. (WE) 561/2006 oraz opcjonalny pusty powrót.
- **Kiedy kolej się opłaca:** próg opłacalności (od ilu kilometrów kolej jest tańsza i mniej emisyjna niż droga) jest liczony z modelu dla konkretnego zlecenia, a nie przyjęty „na oko”.
- **Zrozumiały wynik:** emisja przeliczona na drzewa, kilometry autem, litry benzyny i prąd.
- **Praktyka:** import zleceń z CSV, scenariusz „zmieniamy środek transportu”, raport PDF i szkic ESG (zakres 3, kat. 4).
- **Dokładność modelu:** {{KLASY}} klas pojazdu drogowego, {{LADUNKI}} rodzajów ładunku kolejowego, chłodnia z wyciekiem czynnika chłodniczego, typy statków i rodzaje przewozu lotniczego.
- **Jakość i dostępność:** po polsku, jasny i ciemny motyw, telefon, klawiatura, kontrast WCAG AA, setki testów automatycznych.

## Jak wypróbować w pół minuty

1. Kliknij „Pokaż przykład” w zakładce „Pojedyncze zlecenie” (Gdańsk – Wrocław, 24 t, bocznice po obu stronach).
2. Zobacz tabelę porównania, rekomendację, wykres i odpowiedniki emisji.
3. Zmień wagi kryteriów albo zaznacz lotnisko, drogę wodną lub port.
4. Pobierz raport PDF; w zakładce „Import CSV i scenariusz” wczytaj przykładowy plik.

## Ograniczenia, o których mówimy wprost

- Koszty, prędkości i czasy obsługi są przykładowe (PRZYKŁAD), więc ocena kosztu i czasu wymaga zastąpienia ich stawkami z ofert przewoźników.
- Wyniki nie zostały jeszcze porównane z kalkulatorem referencyjnym EcoTransIT; narzędzie do tego porównania jest gotowe w aplikacji.
- Emisje dla CNG, LNG, HVO i napędu elektrycznego to szacunki (m.in. dla HVO wynik mocno zależy od surowca).
- Odległość kolejowa jest liczona między głównymi stacjami, a lotnisko lub port wskazuje użytkownik.
- Wynik jest szacunkiem na podstawie wartości domyślnych, a nie certyfikatem ani audytem emisji.

## Źródła

GLEC Framework v3.1 (2024); KOBiZE (2024); UK DESNZ/Defra (2026). Pełna lista: zakładka „Źródła i walidacja”.
