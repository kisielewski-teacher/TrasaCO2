# Scenariusz prezentacji (wersja robocza, 10–15 minut)

**Wersja robocza** pod punktację z regulaminu edycji Energetyka 2024/25 (karta oceny prezentacji, maks. 40 pkt). Czas i kryteria sprawdź w regulaminie właściwej edycji. Role przypisz członkom zespołu: ocena obejmuje zaangażowanie wszystkich.

## Plan minutowy

| Czas | Część | Kto | Kryterium |
| --- | --- | --- | --- |
| 0:00–1:30 | Problem: transport a emisje, pytanie „czym wozić towar?” | [Uczeń 1] | struktura wystąpienia, język przedmiotowy |
| 1:30–4:00 | Rozwiązanie i dane: skąd liczby (GLEC, KOBiZE, Defra), jak model liczy | [Uczeń 2] | wartość merytoryczna, wielostronne ujęcie |
| 4:00–8:00 | Pokaz na żywo: „Pokaż przykład”, tabela, rekomendacja, zmiana wag, wykres, odpowiedniki, raport PDF | [Uczeń 3] | ICT, estetyka |
| 8:00–10:30 | CSV i scenariusz „zmieniamy środek transportu”, szkic ESG | [Uczeń 4] | wartość praktyczna, kreatywność |
| 10:30–12:30 | Uczciwe ograniczenia i plan rozwoju (EcoTransIT, stawki przewoźników) | [Uczeń 5] | wiarygodność |
| 12:30–13:30 | Podsumowanie i wnioski | [Uczeń 1] | struktura wystąpienia |
| do 10 min | Pytania komisji | cały zespół | zaangażowanie wszystkich |

Zostaw 1–2 minuty zapasu: dotrzymanie czasu jest oceniane.

## Pokaz na żywo (4 minuty)

1. Zakładka „Pojedyncze zlecenie”, przycisk „Pokaż przykład”: Gdańsk – Wrocław, 24 t. Pokazać mapę: droga i kolej idą trochę inaczej, więc mają różne długości.
2. Najpierw karty „Transport samochodowy”: CO₂e, koszt i czas. Można zmienić paliwo i pokazać, że emisja się zmienia.
3. Tabela: które warianty są dostępne i dlaczego niektóre nie (bocznica, lotnisko, port).
4. Rekomendacja: kolej, czyli dużo mniej emisji niż droga. Suwak „Czas” na 10: rekomendacja zmienia się na transport drogowy, a trzecia karta pokazuje, ile CO₂e więcej kosztuje ten wybór.
5. Rozwinąć próg opłacalności kolei i „Co to znaczy w praktyce?” (drzewa, kilometry autem).
6. W opcjach zaawansowanych zaznaczyć lotnisko i pokazać, jak lot wygląda na wykresie.
7. Pobrać raport PDF (skrócony, kilka stron). Opcjonalnie: zakładka CSV i szkic ESG.

## Liczby, które zobaczy komisja

Przykład z domyślnymi ustawieniami (kolej elektryczna, polski miks energii, CO₂e). Jeśli zmienicie wartości w formularzu, liczby będą inne.

| Wariant | CO₂e [kg] | Koszt [PLN] | Czas [dni] |
| --- | --- | --- | --- |
| Drogowy | 1 440 | 3 211 | 0,3 |
| Kolejowy | 222 | 2 434 | 1,8 |

- Dla porównania: kolej przy średniej UE (trakcja „elektryczna”): 131 kg; kolej spalinowa: 351 kg.
- Ten sam przewóz drogowy na innym paliwie (diesel 1 440 kg): Elektryczny 1 146 kg, CNG 1 398 kg, LNG 1 455 kg, HVO 274 kg. Gaz kopalny prawie nic nie zmienia (LNG wychodzi nawet trochę gorzej niż diesel), bo mniej dwutlenku węgla w spalinach równoważą emisje przy wydobyciu i transporcie paliwa oraz wyższe zużycie. To szacunki; elektryczny z polskim urzędowym wskaźnikiem CO₂e, tym samym co kolej, HVO zależy od surowca.
- Samolot na tej trasie: 15 767 kg.

Zrzuty na wypadek awarii: `python dokumentacja/zrzuty_pokazu.py` (folder `zrzuty_pokazu/`: kroki pokazu i raport PDF).

Plan B przy braku internetu: przykład działa bez sieci; przycisk „Oblicz odległości z mapy” pomijamy i mówimy, że wymaga połączenia.

## Pytania, które może zadać komisja

- **Skąd są współczynniki?** Z GLEC Framework v3.1 (międzynarodowa metodyka dla logistyki), odczytane z oryginału; polski prąd z urzędowego wskaźnika (rozporządzenie MKiŚ). W zakładce „Źródła i walidacja” każdy parametr ma źródło i status.
- **Czy wynik jest dokładny?** To szacunek na wartościach domyślnych, nie certyfikat. Odległości z map są przybliżeniem trasy.
- **Dlaczego wskaźnik prądu z 2025 roku?** Używamy wskaźnika z rozporządzenia na 2025 r. Szukaliśmy nowszego i go nie znaleźliśmy.
- **Czy liczycie polski prąd?** Tak, domyślnie: urzędowy wskaźnik CO₂e z rozporządzenia na 2025 r. przeliczony na współczynniki GLEC (to szacunek). Średnią UE można wybrać przełącznikiem.
- **Co z kierowcą i opłatami?** Czas drogowy ma przerwy i odpoczynek z rozp. (WE) 561/2006, a koszt opłatę e-TOLL wg obwieszczeń.
- **Od kiedy kolej się opłaca?** To zależy od zlecenia: próg opłacalności liczy model i pokazuje go pod tabelą. Wynik zależy od przykładowych stawek.
- **Czy HVO naprawdę daje taki spadek?** To szacunek z danych brytyjskich (Defra 2026), a wynik mocno zależy od surowca.
- **Czy koleją opłaca się wozić nawet na kilku kilometrach?** Nie. Model dolicza stały koszt obsługi każdej bocznicy (15 zł/t, wartość przykładowa), więc kolej od bocznicy do bocznicy jest tańsza od drogi dopiero od pewnej odległości: pokazuje ją próg opłacalności pod tabelą.
- **Co jest przykładowe?** Koszty, prędkości i czasy obsługi (status PRZYKŁAD). Planujemy zastąpić je stawkami przewoźników.
- **Czy porównaliście z innym kalkulatorem?** [Uzupełnić po porównaniu z EcoTransIT; jeśli nie wykonano, powiedzieć wprost, że to następny krok i że narzędzie do tego jest w aplikacji.]
- **Dlaczego kolej bywa lepsza, a lot gorszy?** Lot emituje wielokrotnie więcej CO₂e na tonokilometr (wartości GLEC); kolej elektryczna ma najniższy współczynnik nawet z polskim miksem energii, choć jest on wyższy niż średnia UE.
- **Kto korzysta?** Spedytorzy, planiści transportu, firmy raportujące emisje zakresu 3, uczniowie jako narzędzie edukacyjne.
- **Co dalej?** Własne stawki przewoźników, lista lotnisk i portów, więcej szlaków morskich.
- **Co w projekcie zrobił każdy z was?** [Każdy przygotowuje własną odpowiedź.]
- **Czy korzystaliście z pomocy?** [Odpowiedzieć zgodnie z prawdą i wymaganiami regulaminu: opiekun, eksperci i narzędzia AI.]

## Lista kontrolna przed prezentacją

- Aplikacja uruchomiona i sprawdzona dzień wcześniej, drugie okno ze zrzutami ekranu.
- Podsumowanie dla komisji wydrukowane (zakładka „Dla komisji”, przycisk PDF).
- Próba z zegarem: całość 12–14 minut, każdy mówi swoją część.
- Odpowiedzi na pytania przećwiczone w parach.
