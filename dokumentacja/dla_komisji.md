# Kalkulator śladu węglowego transportu: podsumowanie dla komisji

## Problem

Transport towarów to duże źródło emisji CO₂, a wybór środka transportu zwykle zależy tylko od ceny i terminu. Firmy, szkoły i uczniowie nie mają prostego narzędzia, które pokaże obok siebie emisję, koszt i czas, i które podpowie, jak zmiana środka transportu wpłynie na ślad węglowy.

## Rozwiązanie

Podajesz tylko, skąd i dokąd jedzie towar oraz ile waży. Aplikacja pobiera odległości z darmowych map (drogowa i kolejowa), liczy emisję CO₂e, koszt i czas dla {{WARIANTY}} wariantów (drogowy, kolejowy, kolej z dowozem, intermodalny, lotniczy, wodny śródlądowy i morski) i rekomenduje najlepszy według wag ustawionych przez użytkownika.

## Co wyróżnia projekt

- **Wygoda:** wpisujesz miejscowości, a odległości drogowe i kolejowe aplikacja bierze z map (OpenStreetMap, OSRM, OpenRailRouting). Przycisk „Pokaż przykład” wypełnia gotowy przypadek.
- **Wiarygodne dane:** współczynniki emisji pochodzą z międzynarodowej metodyki GLEC Framework v3.1 (wartości sprawdzone w oryginale), a emisja kolei elektrycznej uwzględnia polski miks energii (KOBiZE).
- **Przejrzystość:** {{PARAMETRY}} parametrów modelu ma wskazane źródło i status; {{ZWERYFIKOWANE}} z nich jest zweryfikowanych w oryginale, a {{PRZYKLADOWE}} to wartości przykładowe oznaczone jako PRZYKŁAD, widoczne w aplikacji i w raporcie.
- **Uczciwość:** ostrzeżenia przy zbyt krótkich trasach, przy niedostępnej bocznicy i przy trasach poza terminem, jasne zastrzeżenie, że wynik jest szacunkiem.
- **Zrozumiały wynik:** emisja jest przeliczana na codzienne odpowiedniki (drzewa, kilometry autem, litry benzyny, prąd), więc wynik rozumie także uczeń.
- **Praktyka:** import wielu zleceń z CSV, scenariusz „co by było, gdybyśmy zmienili środek transportu”, raport PDF oraz szkic fragmentu sprawozdania ESG (zakres 3, kategoria 4) do pobrania jako Word.
- **Dokładność modelu:** {{KLASY}} klas pojazdu drogowego, {{LADUNKI}} rodzajów ładunku kolejowego, chłodnia z wyciekiem czynnika chłodniczego, typy statków i rodzaje przewozu lotniczego.
- **Jakość i dostępność:** interfejs po polsku w jasnym i ciemnym motywie, działa na telefonie, kontrast WCAG AA, obsługa klawiaturą, ograniczenie animacji. Setki automatycznych testów (logika, aplikacja, raporty PDF) oraz testy w przeglądarkach Edge i Firefox.

## Jak wypróbować w pół minuty

1. Kliknij „Pokaż przykład” w zakładce „Pojedyncze zlecenie” (Gdańsk – Wrocław, 24 t, bocznice po obu stronach).
2. Zobacz tabelę porównania, rekomendację, wykres i odpowiedniki emisji.
3. Zmień wagi kryteriów (CO₂, koszt, czas) albo zaznacz lotnisko, drogę wodną lub port i zobacz, jak zmienia się rekomendacja.
4. Pobierz raport PDF. W zakładce „Import CSV i scenariusz” wczytaj plik przykładowy i pobierz szkic raportu ESG.

## Ograniczenia, o których mówimy wprost

- Koszty, prędkości i czasy obsługi są przykładowe (PRZYKŁAD), więc ocena kosztu i czasu wymaga zastąpienia ich stawkami z ofert przewoźników.
- Wyniki nie zostały jeszcze porównane z kalkulatorem referencyjnym EcoTransIT; narzędzie do tego porównania jest gotowe w aplikacji.
- Odległość kolejowa jest liczona między głównymi stacjami miejscowości, a lotnisko lub port wskazuje użytkownik.
- Wynik jest szacunkiem na podstawie wartości domyślnych, a nie certyfikatem ani audytem emisji.

## Źródła

GLEC Framework v3.1 (Smart Freight Centre, 2024); KOBiZE, wskaźniki emisyjności energii elektrycznej za 2024 r.; UK DESNZ/Defra, GHG Conversion Factors 2026 (odpowiedniki emisji). Pełna lista parametrów ze źródłami jest w zakładce „Źródła i walidacja”.
