import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import routing as R

APP = str(Path(__file__).parent.parent / "app.py")


def falszywy(trasa_m=650870, miasta=True, kod="Ok"):
    def pobierz(url):
        if "nominatim" in url:
            return [{"lat": "54.46", "lon": "17.02"}] if miasta else []
        return {"code": kod, "routes": [{"distance": trasa_m}] if kod == "Ok" else []}
    return pobierz


def test_odleglosc_zaokraglona():
    assert R.odleglosc_km("Aaa", "Bbb", falszywy()) == 651


def test_minimum_1_km():
    assert R.odleglosc_km("Cc", "Dd", falszywy(trasa_m=0)) == 1


@pytest.mark.parametrize("nazwa", ["", "   ", None, "x" * 101])
def test_zla_nazwa(nazwa):
    with pytest.raises(R.BladTrasy):
        R.geokoduj(nazwa, falszywy())


def test_nie_znaleziono_miejscowosci():
    with pytest.raises(R.BladTrasy, match="Nie znaleziono"):
        R.odleglosc_km("Nieistnieje1", "Nieistnieje2", falszywy(miasta=False))


def test_brak_trasy():
    with pytest.raises(R.BladTrasy, match="trasy drogowej"):
        R.odleglosc_km("Ee", "Ff", falszywy(kod="NoRoute"))


@pytest.mark.parametrize("odp", [{}, {"code": "Ok"}, {"code": "Ok", "routes": [{"distance": "abc"}]},
                                 {"code": "Ok", "routes": [{"distance": -5}]}, None])
def test_uszkodzona_odpowiedz_osrm(odp):
    def pobierz(url):
        return [{"lat": "1", "lon": "2"}] if "nominatim" in url else odp
    with pytest.raises(R.BladTrasy):
        R.odleglosc_km("Gg1", "Hh1", pobierz)


def test_uszkodzona_odpowiedz_nominatim():
    for odp in (None, {}, [{}], [{"lat": "x", "lon": "y"}]):
        with pytest.raises(R.BladTrasy):
            R.geokoduj("Zly" + str(odp), lambda u, o=odp: o)


def test_blad_sieci_to_komunikat_polski(monkeypatch):
    def zepsute(*a, **k):
        raise OSError("brak sieci")
    monkeypatch.setattr(R.urllib.request, "urlopen", zepsute)
    with pytest.raises(R.BladTrasy, match="ręcznie"):
        R._pobierz("https://example.invalid")


CENTRUM = {"lat": "54.46", "lon": "17.02"}


def st(nazwa, typ, lat, lon, kat="railway"):
    return {"name": nazwa, "category": kat, "type": typ, "lat": str(lat), "lon": str(lon)}


def swiat(stacje=True, tory_m=130560, tory_ok=True, odp_stacji=None, droga_m=120000):
    """Fałszywe serwery: Nominatim (miejscowość i stacje), OSRM i OpenRailRouting.
    odp_stacji: lista zwracana dla zapytania „<nazwa> railway station”."""
    def pobierz(url):
        if "openrailrouting" in url:
            if not tory_ok:
                raise R.BladTrasy("brak sieci")
            return {"paths": [{"distance": tory_m}]} if tory_m is not None else {"message": "Connection between locations not found"}
        if "nominatim" in url:
            if "railway+station" in url or "dworzec" in url:
                if not stacje:
                    return [st("Autobusy", "bus_stop", 54.46, 17.02, "highway")]
                return odp_stacji if odp_stacji is not None else [
                    st("Liège", "station", 48.88, 2.33),                      # stacja z innego kraju
                    st("Przystanek tramwajowy", "tram_stop", 54.461, 17.021),
                    st("Miasto Boczna", "station", 54.50, 17.05),
                    st("Miasto Główny", "station", 54.47, 17.01)]
            return [CENTRUM]
        return {"code": "Ok", "routes": [{"distance": droga_m}]}
    return pobierz


def test_stacja_wybiera_glowna_blisko_srodka_a_nie_obca_czy_boczna():
    assert R.geokoduj_stacje("Stacja1", swiat()) == (54.47, 17.01)


def test_stacja_nazwa_glowna_wygrywa_z_blizsza_boczna():
    odp = [st("Miasto Boczna", "station", 54.461, 17.021), st("Miasto Hauptbahnhof", "station", 54.48, 17.05)]
    assert R.geokoduj_stacje("Stacja2", swiat(odp_stacji=odp)) == (54.48, 17.05)


def test_stacja_przystanek_gdy_brak_stacji():
    odp = [st("Miasto Halt", "halt", 54.47, 17.03)]
    assert R.geokoduj_stacje("Stacja3", swiat(odp_stacji=odp)) == (54.47, 17.03)


def test_stacja_dworzec_opisany_jako_przystanek_tramwajowy():
    """Przypadek Katowic: w OSM dworzec jest tylko „tram_stop”/„platform” z nazwą „Dworzec PKP”."""
    def p(url):
        if "dworzec" in url:
            return [st("Miasto Dworzec PKP", "platform", 54.465, 17.025)]
        return swiat(odp_stacji=[])(url)
    assert R.geokoduj_stacje("Stacja4", p) == (54.465, 17.025)


def test_stacja_ramka_gdy_nazwa_miejscowosci_nie_pasuje_do_nazwy_stacji():
    """Przypadek Monachium / München: dopiero zapytanie z ramką wokół środka znajduje stację."""
    def p(url):
        if "viewbox" in url:
            return [st("Egzotyczna Hbf", "station", 54.47, 17.03)]
        return swiat(odp_stacji=[])(url)
    assert R.geokoduj_stacje("Stacja5", p) == (54.47, 17.03)


def test_stacja_zla_nazwa_i_brak_stacji():
    for nazwa in ("", None, "x" * 101):
        with pytest.raises(R.BladTrasy):
            R.geokoduj_stacje(nazwa, swiat())
    with pytest.raises(R.BladTrasy, match="stacji kolejowej"):
        R.geokoduj_stacje("BezStacji", swiat(stacje=False))


def test_stacje_daleko_od_miejscowosci_sa_odrzucane():
    odp = [st("Daleka", "station", 53.0, 17.0)]
    with pytest.raises(R.BladTrasy, match="stacji kolejowej"):
        R.geokoduj_stacje("Stacja6", swiat(odp_stacji=odp))


def test_km_miedzy_punktami():
    assert R._km_miedzy(54.4641, 17.0285, 50.2649, 19.0238) == pytest.approx(500, rel=0.03)
    assert R._km_miedzy(1, 1, 1, 1) == 0


def test_odleglosc_kolejowa():
    assert R.odleglosc_kolej_km("K1", "K2", swiat()) == 131


def test_brak_polaczenia_kolejowego():
    with pytest.raises(R.BladTrasy, match="połączenia kolejowego"):
        R.odleglosc_kolej_km("K3", "K4", swiat(tory_m=None))


def test_blad_serwera_torow():
    with pytest.raises(R.BladTrasy, match="kolejowych"):
        R.odleglosc_kolej_km("K5", "K6", swiat(tory_ok=False))


@pytest.mark.parametrize("odp", [{"paths": [{"distance": -1}]}, {"paths": [{"distance": "x"}]}, {"paths": []}, None])
def test_uszkodzona_odpowiedz_torow(odp):
    def p(url):
        return odp if "openrailrouting" in url else swiat()(url)
    with pytest.raises(R.BladTrasy):
        R.odleglosc_kolej_km("K7" + str(odp), "K8", p)


def test_odleglosci_laczone_i_brak_kolei_nie_blokuje_drogi():
    assert R.odleglosci("L1", "L2", swiat()) == (120.0, 131.0, None)
    droga, kolej, ostrz = R.odleglosci("L3", "L4", swiat(stacje=False))
    assert droga == 120.0 and kolej is None and "stacji kolejowej" in ostrz


@pytest.mark.parametrize("tory_m", [30000, 400000])
def test_nieprawdopodobna_trasa_kolejowa_jest_odrzucana(tory_m):
    droga, kolej, ostrz = R.odleglosci("M" + str(tory_m), "N", swiat(tory_m=tory_m))
    assert droga == 120.0 and kolej is None and "nieprawdopodobna" in ostrz


def test_limit_nominatim_odstep_miedzy_zapytaniami(monkeypatch):
    czasy = []
    monkeypatch.setattr(R.time, "sleep", lambda s: czasy.append(s))
    class Odp:
        def read(self, n): return b"[]"
        def __enter__(self): return self
        def __exit__(self, *a): pass
    monkeypatch.setattr(R.urllib.request, "urlopen", lambda *a, **k: Odp())
    R._pobierz("https://nominatim.openstreetmap.org/search?q=a")
    R._pobierz("https://nominatim.openstreetmap.org/search?q=b")
    assert czasy and max(czasy) > 0.5   # drugie zapytanie czekało
    czasy.clear()
    R._pobierz("https://router.project-osrm.org/route")
    assert not czasy                    # inne serwery bez opóźnienia


PROSTA = R.odleglosc_prosta_km


@pytest.fixture(autouse=True)
def _bez_sieci_dla_linii_prostej(monkeypatch):
    monkeypatch.setattr(R, "odleglosc_prosta_km", lambda a, b: 540.0)
    monkeypatch.setattr(R, "przebiegi", lambda a, b: {"droga": None, "kolej": None})


def test_odleglosc_prosta_jest_po_wielkim_kole_bez_osrm():
    # CENTRUM (geokoduj) dla obu miejscowości daje 1 km (minimum); odległość nie wywołuje OSRM
    wywolania = []
    def pobierz(url):
        wywolania.append(url)
        return [{"lat": "52.2297", "lon": "21.0122"}] if "Wa" in url else [{"lat": "52.52", "lon": "13.405"}]
    km = PROSTA("Wa", "Be", pobierz)
    assert 510 <= km <= 530 and all("osrm" not in u for u in wywolania)
    assert PROSTA("Wa", "Wa", pobierz) == 1.0


def test_przycisk_ustawia_droge_i_kolej(monkeypatch):
    monkeypatch.setattr(R, "odleglosci", lambda a, b: (651.0, 622.0, None))
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button[0].click().run()
    assert not at.exception
    assert at.number_input[0].value == 651.0 and at.number_input(key="km_rail").value == 622.0
    assert next(n for n in at.number_input if n.label.startswith("Odległość lotnicza")).value == 540.0
    assert not any("Session State" in w.value for w in at.warning)  # regresja: ostrzeżenie Streamlit o wartości domyślnej i session_state


def test_przycisk_bez_trasy_kolejowej_zostawia_kolej_i_pokazuje_ostrzezenie(monkeypatch):
    monkeypatch.setattr(R, "odleglosci", lambda a, b: (651.0, None, "Nie znaleziono połączenia kolejowego."))
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button[0].click().run()
    assert not at.exception
    assert at.number_input[0].value == 651.0 and at.number_input(key="km_rail").value == 0.0
    assert any("połączenia kolejowego" in w.value for w in at.warning)


def test_przycisk_blad_drogi_pokazuje_komunikat(monkeypatch):
    def zle(a, b):
        raise R.BladTrasy("Nie znaleziono miejscowości „X”.")
    monkeypatch.setattr(R, "odleglosci", zle)
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button[0].click().run()
    assert not at.exception
    assert any("Nie znaleziono" in w.value for w in at.warning)
    assert at.number_input[0].value == 700.0


def test_start_bez_ostrzezen_streamlit_o_session_state():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception and not any("Session State" in w.value for w in at.warning)
    assert at.number_input[0].value == 700.0 and at.number_input(key="km_rail").value == 0.0
