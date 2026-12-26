# Karta Projektu (wersja robocza)

**Wersja robocza** przygotowana wg układu Karty Projektu z regulaminu edycji Energetyka 2024/25 (załącznik nr 2). Przed złożeniem porównaj ją z regulaminem właściwej edycji, uzupełnij pola w nawiasach kwadratowych i napisz własnymi słowami: zespół musi rozumieć i umieć obronić każdy punkt.

## Tytuł projektu

Kalkulator śladu węglowego transportu: porównanie środków transportu pod względem emisji CO₂e, kosztu i czasu.

## Zespół i opiekun

[Imiona i nazwiska uczniów (3–5), adresy e-mail, telefony] · Opiekun: [imię i nazwisko nauczyciela] · Szkoła: [nazwa] · Branża: [Transport, logistyka i magazynowanie / inna]

## Główne cele projektu

- Pokazać, że wybór środka transportu ma duży wpływ na emisję CO₂e, i ułatwić świadomy wybór: obok siebie emisja, koszt i czas.
- Stworzyć narzędzie, które da się użyć bez specjalistycznej wiedzy: wystarczy podać, skąd i dokąd jedzie towar oraz ile waży.
- Oprzeć wyniki na uznanych źródłach (GLEC Framework, KOBiZE, UK Defra) i jawnie pokazać, które dane są pewne, a które przykładowe.
- Pokazać uczniom skalę emisji w codziennych odpowiednikach (drzewa, kilometry autem).

Dlaczego to ważne: transport towarów generuje znaczną część emisji, a firmy coraz częściej muszą raportować emisje w łańcuchu dostaw (zakres 3). Spedytor lub planista transportu potrzebuje szybkiego, przejrzystego porównania wariantów.

## Skrócony opis projektu

Aplikacja internetowa (Python, Streamlit). Użytkownik podaje miejscowość nadania i odbioru, masę, objętość i termin. Aplikacja pobiera odległości drogowe i kolejowe z darmowych map (OpenStreetMap, OSRM, OpenRailRouting), liczy emisję CO₂e, koszt i czas dla siedmiu wariantów (drogowy, kolejowy, kolej z dowozem, intermodalny, lotniczy, wodny śródlądowy, morski) i rekomenduje najlepszy według wag ustawionych przez użytkownika. Dla transportu drogowego uwzględnia rodzaj paliwa (diesel, elektryczny, CNG, LNG, HVO), opłatę e-TOLL, przerwy i odpoczynek kierowcy (rozp. (WE) 561/2006) oraz pusty powrót, a dla kolei liczy próg opłacalności. Dodatkowo: import wielu zleceń z pliku CSV, scenariusz „co by było, gdybyśmy zmienili środek transportu”, raport PDF i szkic fragmentu sprawozdania ESG.

Etapy: [uzupełnić daty] zebranie źródeł i współczynników; budowa modelu obliczeń; interfejs i raporty; testy; przygotowanie prezentacji. Budżet: [uzupełnić; projekt oparty o darmowe narzędzia i usługi].

## Realizacja projektu

- **Dane:** współczynniki emisji z GLEC Framework v3.1 odczytane z oryginału; polski miks energii (KOBiZE, rozporządzenie MKiŚ); stawki e-TOLL z Monitora Polskiego; paliwa alternatywne z UK Defra (szacunek); odpowiedniki emisji (UK Defra). Każdy parametr ma w aplikacji źródło i status (zweryfikowano, szacunek, przykład, do weryfikacji).
- **Model:** emisja = masa × odległość × współczynnik, z osobnymi wzorami dla dowozu, przeładunku i trakcji kolejowej; ocena wariantów to średnia ważona znormalizowanych wyników.
- **Testy:** automatyczne testy logiki, aplikacji, raportów i przeglądarek (Edge, Firefox), kontrola dostępności (kontrast, klawiatura).
- **Zasoby:** komputer, darmowe oprogramowanie, publiczne usługi map; [konsultacje z nauczycielem lub ekspertem z branży].
- **Oczekiwane efekty:** działające narzędzie, raport PDF, materiał do porównania z kalkulatorem referencyjnym (EcoTransIT), prezentacja dla komisji.

## Analiza ryzyka

| Ryzyko | Prawdopodobieństwo | Wpływ | Działanie |
| --- | --- | --- | --- |
| Brak internetu podczas prezentacji | średnie | wysoki | przycisk „Pokaż przykład” działa bez sieci; nagranie i zrzuty ekranu jako zapas |
| Publiczne serwery map niedostępne | średnie | niski | odległości można wpisać ręcznie |
| Dane przykładowe (koszty, prędkości) zaniżają wiarygodność | wysokie | średni | oznaczone w aplikacji jako PRZYKŁAD; plan zastąpienia stawkami przewoźników |
| Wyniki różne od kalkulatora referencyjnego | średnie | średni | porównanie z EcoTransIT na kilku trasach i opis odchyleń |
| Pytania komisji spoza zakresu projektu | średnie | niski | jasna lista ograniczeń w aplikacji i na prezentacji |

## Przewidywany sposób prezentacji

Prezentacja multimedialna połączona z pokazem działającej aplikacji na żywo (przykład Gdańsk – Wrocław) i podsumowanie dla komisji do wydruku. Wymagania sprzętowe: [rzutnik, dostęp do internetu, własny laptop].

## Udział członków zespołu w prezentacji

[Uczeń 1: wstęp i problem] · [Uczeń 2: metodyka i dane] · [Uczeń 3: pokaz aplikacji] · [Uczeń 4: wyniki i ograniczenia] · [Uczeń 5: wnioski i odpowiedzi na pytania]. Szczegółowy podział w scenariuszu prezentacji.
