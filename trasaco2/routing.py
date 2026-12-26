"""Odległości między miejscowościami z darmowych usług opartych na OpenStreetMap:
geokodowanie Nominatim, trasa drogowa OSRM i trasa po torach OpenRailRouting (GraphHopper, profil all_tracks).

Uwaga prywatność: wpisane nazwy miejscowości trafiają na serwery openstreetmap.org, project-osrm.org i openrailrouting.org.
Polityka Nominatim: max 1 zapytanie/s (wymuszone w _pobierz), własny User-Agent, bez masowego użycia (stąd cache i brak
użycia przy imporcie CSV).
Kolej: trasa liczona między głównymi stacjami kolejowymi obu miejscowości, więc to szacunek (bez dojazdu do terminala
i bez znajomości realnych ograniczeń tras towarowych).
"""
import json
import math
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from functools import lru_cache

NOMINATIM = "https://nominatim.openstreetmap.org/search"
OSRM = "https://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?overview=false"
RAIL = "https://routing.openrailrouting.org/route?"
AGENT = "KalkulatorCO2Transportu/1.0"
# „all_tracks” obejmuje też tramwaje, więc punkt dworca bywa przyklejony do niepołączonej sieci (Katowice). Wtedy druga próba bez nich.
PROFILE_KOLEI = ("all_tracks", "non_tgv")
_ostatni_nominatim = 0.0
_blokada = threading.Lock()
MAX_DLUGOSC = 100
MAKS_PUNKTOW = 400     # przebieg na mapie nie potrzebuje więcej


class BladTrasy(Exception):
    """Błąd z komunikatem po polsku, bezpiecznym do pokazania użytkownikowi."""


def _pobierz(url):
    global _ostatni_nominatim
    if "nominatim" in url:  # polityka Nominatim: najwyżej jedno zapytanie na sekundę
        with _blokada:
            czekaj = 1.1 - (time.monotonic() - _ostatni_nominatim)
            if czekaj > 0:
                time.sleep(czekaj)
            _ostatni_nominatim = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read(1_000_000).decode("utf-8"))
    except Exception as e:
        # Serwer torów odpowiada kodem 400, gdy nie ma połączenia: to odpowiedź z treścią, a nie brak łączności.
        if isinstance(e, urllib.error.HTTPError) and e.code == 400 and "openrailrouting" in url:
            return {"message": "Connection between locations not found"}
        raise BladTrasy("Nie udało się połączyć z serwerem tras. Wpisz odległość ręcznie.") from e


@lru_cache(maxsize=256)
def geokoduj(nazwa, pobierz=_pobierz):
    """Zwraca (lat, lon) pierwszego trafienia. Pobierz wstrzykiwalne dla testów."""
    nazwa = (nazwa or "").strip()
    if not nazwa:
        raise BladTrasy("Wpisz nazwę miejscowości.")
    if len(nazwa) > MAX_DLUGOSC:
        raise BladTrasy("Nazwa miejscowości jest zbyt długa.")
    odp = pobierz(NOMINATIM + "?" + urllib.parse.urlencode({"q": nazwa, "format": "jsonv2", "limit": 1}))
    try:
        return float(odp[0]["lat"]), float(odp[0]["lon"])
    except (IndexError, KeyError, TypeError, ValueError):
        raise BladTrasy(f"Nie znaleziono miejscowości „{nazwa}”.") from None


def odleglosc_km(skad, dokad, pobierz=_pobierz):
    """Odległość drogowa w km (zaokrąglona do 1 km, min 1)."""
    lat1, lon1 = geokoduj(skad, pobierz)
    lat2, lon2 = geokoduj(dokad, pobierz)
    odp = pobierz(OSRM.format(lon1=lon1, lat1=lat1, lon2=lon2, lat2=lat2))
    try:
        if odp["code"] != "Ok":
            raise KeyError
        m = float(odp["routes"][0]["distance"])
    except (KeyError, IndexError, TypeError, ValueError):
        raise BladTrasy("Nie znaleziono trasy drogowej między tymi miejscowościami. Wpisz odległość ręcznie.") from None
    if not 0 <= m < 1e8:
        raise BladTrasy("Serwer zwrócił nieprawidłową odległość. Wpisz ją ręcznie.")
    return max(1.0, round(m / 1000))


def odleglosc_prosta_km(skad, dokad, pobierz=_pobierz):
    """Odległość po linii prostej między miejscowościami (km, zaokrąglona do 1 km, min 1), np. dla trasy lotniczej.
    Używa tych samych współrzędnych co trasa drogowa (geokodowanie jest w pamięci podręcznej)."""
    lat1, lon1 = geokoduj(skad, pobierz)
    lat2, lon2 = geokoduj(dokad, pobierz)
    return max(1.0, round(_km_miedzy(lat1, lon1, lat2, lon2)))


_GLOWNA = re.compile(r"g[łl]ówn|central|hauptbahnhof|hbf|main|gł", re.I)
_DWORZEC = re.compile(r"dworzec|pkp|bahnhof|hbf|station|gare|stazione|stacja", re.I)
PROMIEN_STACJI_KM = 25.0
# Kontrola wiarygodności: tor rzadko jest dużo krótszy od drogi, a objazd ponad 2,5 raza to najpewniej błąd danych.
WSPOLCZYNNIK_MIN, WSPOLCZYNNIK_MAX = 0.5, 2.5


def _km_miedzy(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = math.sin((lat2 - lat1) * p / 2) ** 2 + math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(a))


@lru_cache(maxsize=256)
def geokoduj_stacje(nazwa, pobierz=_pobierz):
    """(lat, lon) głównej stacji kolejowej miejscowości.
    Nominatim zwraca stacje z całego świata, więc bierzemy tylko te w promieniu PROMIEN_STACJI_KM od środka miejscowości.
    Kolejność: stacja przed przystankiem, nazwa „główny/centralna/Hauptbahnhof” przed resztą, najbliższa środkowi.
    Gdy brak stacji (np. dworzec opisany w OSM jako przystanek tramwajowy), drugie zapytanie szuka obiektów z „dworzec” w nazwie."""
    nazwa = (nazwa or "").strip()
    centrum = geokoduj(nazwa, pobierz)
    d = 0.25  # ramka ok. 28 km na szerokość geograficzną: stacje wokół środka, gdy nazwa miejscowości nie pasuje do nazwy stacji (np. Monachium / München)
    ramka = {"viewbox": f"{centrum[1] - d},{centrum[0] + d},{centrum[1] + d},{centrum[0] - d}", "bounded": 1}
    for zapytanie, typy, dodatkowe in ((f"{nazwa} railway station", ("station", "halt"), {}), (f"{nazwa} dworzec PKP", None, {}),
                                       ("railway station", ("station", "halt"), ramka)):
        odp = pobierz(NOMINATIM + "?" + urllib.parse.urlencode({"q": zapytanie, "format": "jsonv2", "limit": 10, **dodatkowe}))
        kandydaci = []
        for x in odp if isinstance(odp, list) else []:
            try:
                if x.get("category") != "railway":
                    continue
                lat, lon = float(x["lat"]), float(x["lon"])
                nazwa_obiektu = str(x.get("name") or "")
                if typy is None and not _DWORZEC.search(nazwa_obiektu):
                    continue
                if typy is not None and x.get("type") not in typy:
                    continue
                odl = _km_miedzy(centrum[0], centrum[1], lat, lon)
                if odl <= (PROMIEN_STACJI_KM if typy else 8.0):
                    kandydaci.append((x.get("type") != "station", not _GLOWNA.search(nazwa_obiektu), odl, lat, lon))
            except (TypeError, ValueError, KeyError):
                continue
        if kandydaci:
            najlepszy = min(kandydaci)
            return najlepszy[3], najlepszy[4]
    raise BladTrasy(f"Nie znaleziono stacji kolejowej w miejscowości „{nazwa}”.")


def _trasa_po_torach(a, b, parametry, pobierz):
    """Pierwsza odpowiedź z trasą; kolejne profile próbowane tylko, gdy poprzedni nie znalazł połączenia."""
    for profil in PROFILE_KOLEI:
        odp = pobierz(RAIL + urllib.parse.urlencode([("point", f"{a[0]},{a[1]}"), ("point", f"{b[0]},{b[1]}"), ("profile", profil), *parametry]))
        if isinstance(odp, dict) and odp.get("paths"):
            break
    return odp


def odleglosc_kolej_km(skad, dokad, pobierz=_pobierz):
    """Odległość po torach między głównymi stacjami (km, zaokrąglona, min 1)."""
    lat1, lon1 = geokoduj_stacje(skad, pobierz)
    lat2, lon2 = geokoduj_stacje(dokad, pobierz)
    try:
        odp = _trasa_po_torach((lat1, lon1), (lat2, lon2), [("calc_points", "false"), ("instructions", "false")], pobierz)
    except BladTrasy:
        raise BladTrasy("Nie udało się połączyć z serwerem tras kolejowych. Wpisz odległość kolejową ręcznie.") from None
    try:
        m = float(odp["paths"][0]["distance"])
    except (KeyError, IndexError, TypeError, ValueError):
        raise BladTrasy("Nie znaleziono połączenia kolejowego między stacjami tych miejscowości. Wpisz odległość kolejową ręcznie.") from None
    if not 0 <= m < 1e8:
        raise BladTrasy("Serwer zwrócił nieprawidłową odległość kolejową. Wpisz ją ręcznie.")
    return max(1.0, round(m / 1000))


def odleglosci(skad, dokad, pobierz=_pobierz):
    """(km drogowe, km kolejowe lub None, ostrzeżenie lub None). Brak trasy kolejowej nie blokuje wyniku drogowego."""
    drogowe = odleglosc_km(skad, dokad, pobierz)
    try:
        kolejowe = odleglosc_kolej_km(skad, dokad, pobierz)
    except BladTrasy as e:
        return drogowe, None, str(e)
    if not WSPOLCZYNNIK_MIN * drogowe <= kolejowe <= WSPOLCZYNNIK_MAX * drogowe:
        return drogowe, None, (f"Trasa kolejowa wyszła nieprawdopodobna ({kolejowe:.0f} km wobec {drogowe:.0f} km drogą), "
                               "więc jej nie użyto. Wpisz odległość kolejową ręcznie.")
    return drogowe, kolejowe, None


def _przebieg(wspolrzedne):
    """Punkty GeoJSON [dł., szer.] jako [[szer., dł.], ...], przerzedzone do MAKS_PUNKTOW (końce zostają). None, gdy dane są uszkodzone."""
    try:
        punkty = [[round(float(c[1]), 5), round(float(c[0]), 5)] for c in wspolrzedne]
    except (TypeError, ValueError, IndexError, KeyError):
        return None
    if len(punkty) < 2:
        return None
    krok = math.ceil((len(punkty) - 1) / (MAKS_PUNKTOW - 1))
    return punkty[::krok] + ([punkty[-1]] if (len(punkty) - 1) % krok else [])


def przebiegi(skad, dokad, pobierz=_pobierz):
    """Przebieg trasy drogowej i kolejowej do narysowania na mapie: {"droga": [...] lub None, "kolej": [...] lub None}.
    Błąd jednej trasy nie blokuje drugiej."""
    wynik = {"droga": None, "kolej": None}
    try:
        (lat1, lon1), (lat2, lon2) = geokoduj(skad, pobierz), geokoduj(dokad, pobierz)
        odp = pobierz(OSRM.format(lon1=lon1, lat1=lat1, lon2=lon2, lat2=lat2).replace("overview=false", "overview=simplified&geometries=geojson"))
        wynik["droga"] = _przebieg(odp["routes"][0]["geometry"]["coordinates"])
    except (BladTrasy, KeyError, IndexError, TypeError):
        pass
    try:
        odp = _trasa_po_torach(geokoduj_stacje(skad, pobierz), geokoduj_stacje(dokad, pobierz),
                               [("instructions", "false"), ("points_encoded", "false"), ("way_point_max_distance", 200)], pobierz)
        wynik["kolej"] = _przebieg(odp["paths"][0]["points"]["coordinates"])
    except (BladTrasy, KeyError, IndexError, TypeError):
        pass
    return wynik


def odleglosci_terminali(skad, dokad, terminal_nadawcy="", terminal_odbiorcy="", pobierz=_pobierz):
    """Odległości przy podanych terminalach intermodalnych (miejscowości): (dowóz nadawcy km lub None, dowóz odbiorcy km lub None,
    km kolejowe między terminalami lub None). Terminal pusty oznacza, że dana strona nie ma terminala (zostaje wartość domyślna).
    Dowóz to trasa drogowa od nadawcy do jego terminala i od terminala odbiorcy do odbiorcy; kolej liczy się między stacjami
    miejscowości terminali (a gdy terminal jest tylko po jednej stronie, do miejscowości drugiej strony)."""
    tn, to = (terminal_nadawcy or "").strip(), (terminal_odbiorcy or "").strip()
    if not tn and not to:
        return None, None, None
    dowoz_n = odleglosc_km(skad, tn, pobierz) if tn else None
    dowoz_o = odleglosc_km(to, dokad, pobierz) if to else None
    return dowoz_n, dowoz_o, odleglosc_kolej_km(tn or skad, to or dokad, pobierz)
