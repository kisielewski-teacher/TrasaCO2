# Polityka prywatności (projekt)

**Projekt roboczy.** Tekst opisuje, jak aplikacja faktycznie działa technicznie. Przed sprzedażą musi go sprawdzić prawnik, a pola w nawiasach kwadratowych uzupełnić operator.

## Administrator

Administratorem danych jest [pełna nazwa i adres operatora], kontakt: [adres e-mail].

## Jakie dane przetwarza aplikacja

- Dane wpisane w formularzu (nazwy miejscowości, masa, odległości, nazwa klienta do raportu) oraz wczytane pliki CSV są używane tylko do obliczeń w bieżącej sesji i do wygenerowania raportu, który pobierasz. Aplikacja nie zapisuje ich w bazie danych ani w plikach na serwerze. Po zamknięciu karty lub zakończeniu sesji znikają z pamięci serwera.
- Pliki CSV mogą zawierać dane osobowe (np. nazwy klientów lub adresy). Wczytuj tylko dane, które masz prawo przetwarzać, a jeśli to możliwe, usuń z nich dane osobowe przed wczytaniem.
- Serwer, na którym działa aplikacja, może zapisywać standardowe dzienniki techniczne (adres IP, czas, adres strony). Okres ich przechowywania ustala [dostawca hostingu].
- Aplikacja korzysta z technicznych mechanizmów przeglądarki potrzebnych do działania (połączenie sesji, plik cookie ochrony przed fałszowaniem żądań). Nie używa cookies reklamowych ani analitycznych. [Uzupełnić, jeśli dodasz analitykę.]

## Zewnętrzne usługi map

Po kliknięciu „Oblicz odległości z mapy” nazwy wpisanych miejscowości trafiają do publicznych usług: OpenStreetMap Nominatim (wyszukiwanie miejsc), OSRM (trasa drogowa) i OpenRailRouting (trasa kolejowa). Usługi te otrzymują też adres IP serwera aplikacji. Nie wysyłamy do nich masy, nazwy klienta ani zawartości plików CSV. Warunki tych usług ustalają ich operatorzy. Nie klikaj przycisku, jeśli nazwy miejsc są dla Ciebie poufne.

## Podstawa prawna i prawa użytkownika

Dane z formularza są przetwarzane w celu świadczenia usługi obliczeniowej (art. 6 ust. 1 lit. b RODO) i w prawnie uzasadnionym interesie administratora w zakresie bezpieczeństwa (lit. f). Masz prawo dostępu, sprostowania, usunięcia, ograniczenia przetwarzania, sprzeciwu i skargi do Prezesa Urzędu Ochrony Danych Osobowych. Ponieważ aplikacja nie zapisuje wprowadzonych danych, część tych praw dotyczy wyłącznie dzienników technicznych. [Prawnik: potwierdzić podstawy prawne i okresy przechowywania.]

## Konta i płatności

W obecnej wersji nie ma kont użytkowników ani płatności. Po ich dodaniu polityka zostanie rozszerzona o dane konta, rozliczenia i okresy przechowywania. [Do zmiany przy wdrożeniu logowania.]
