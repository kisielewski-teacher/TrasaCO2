"""Mapa trasy: rysunek SVG z obrysem Polski, drogą i koleją. Przykład działa bez internetu, a mapa nigdy nie pokazuje
trasy innej niż ta, która jest w formularzu."""
import io
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import mapa, model as M, routing as R  # noqa: E402

APP = str(Path(__file__).parent.parent / "app.py")
NS = "{http://www.w3.org/2000/svg}"
DROGA = [[54.35, 18.65], [52.4, 17.5], [51.11, 17.04]]
KOLEJ = [[54.36, 18.64], [53.1, 18.0], [51.10, 17.04]]


def svg(**kw):
    dane = dict(skad="Gdańsk", dokad="Wrocław", droga=DROGA, kolej=KOLEJ)
    dane.update(kw)
    kod = mapa.svg_mapy(**dane)
    return kod, ET.fromstring(kod[kod.index("<svg"):kod.index("</svg>") + 6])


def linie(el, klasa):
    return [p for p in el.iter(NS + "polyline") if p.get("class") == klasa]


def punkty(polyline):
    return [tuple(map(float, p.split(","))) for p in polyline.get("points").split()]


def test_rysuje_obrys_droge_kolej_i_oba_miasta():
    kod, el = svg()
    assert list(el.iter(NS + "polygon")) and len(linie(el, "droga")) == 1 and len(linie(el, "kolej")) == 1
    teksty = [t.text for t in el.iter(NS + "text")]
    assert "Gdańsk" in teksty and "Wrocław" in teksty
    assert "OpenStreetMap" in kod and "Natural Earth" in kod


def test_kolej_rozni_sie_nie_tylko_kolorem_i_jest_w_legendzie():
    _, el = svg()
    assert linie(el, "kolej")[0].get("stroke-dasharray") and not linie(el, "droga")[0].get("stroke-dasharray")
    teksty = " ".join(t.text for t in el.iter(NS + "text"))
    assert "droga" in teksty and "kolej" in teksty


def test_ma_opis_dla_czytnika_ekranu():
    _, el = svg()
    assert el.get("role") == "img" and "Gdańsk" in el.get("aria-label") and "Wrocław" in el.get("aria-label")


def test_polnoc_jest_u_gory_i_wszystko_miesci_sie_w_ramce():
    _, el = svg()
    _, _, szer, wys = map(float, el.get("viewBox").split())
    d = punkty(linie(el, "droga")[0])
    assert d[0][1] < d[-1][1] and d[0][0] > d[-1][0]      # Gdańsk wyżej i na wschód od Wrocławia
    for x, y in d:
        assert 0 <= x <= szer and 0 <= y <= wys


def test_trasa_za_granica_tez_miesci_sie_w_ramce():
    _, el = svg(dokad="Lizbona", droga=[[54.35, 18.65], [38.72, -9.14]], kolej=None)
    _, _, szer, wys = map(float, el.get("viewBox").split())
    assert all(0 <= x <= szer and 0 <= y <= wys for x, y in punkty(linie(el, "droga")[0]))
    assert not linie(el, "kolej") and "kolej" not in " ".join(t.text for t in el.iter(NS + "text"))


def test_nazwy_od_uzytkownika_sa_zakodowane_a_kod_bez_pustych_linii():
    kod, el = svg(skad='<img src=x onerror=alert(1)>', dokad='"&')
    assert "<img" not in kod and "\n\n" not in kod
    assert any(t.text == '<img src=x onerror=alert(1)>' for t in el.iter(NS + "text"))


@pytest.mark.parametrize("zle", [None, [], [[54.0, 18.0]], [["a", 1], [2, 3]], [[float("nan"), 1], [2, 3]], [[1]], "tekst", [[200, 500], [1, 1]]])
def test_uszkodzony_przebieg_daje_pusto_zamiast_bledu(zle):
    assert mapa.svg_mapy("A", "B", zle, None) == ""


def test_przyklad_ma_zapisany_przebieg_w_polsce():
    d = mapa.przyklad()
    for trasa in (d["droga"], d["kolej"]):
        assert len(trasa) > 10 and all(49 <= la <= 55 and 14 <= lo <= 24.5 for la, lo in trasa)
        assert trasa[0][0] > 54 and trasa[-1][0] < 51.3   # Gdańsk -> Wrocław


# --- pobieranie przebiegów ---

def serwery(rail_ok=True, osrm=None):
    def pobierz(url):
        if "nominatim" in url:
            if "railway" in url or "dworzec" in url:
                return [{"name": "X Główny", "category": "railway", "type": "station", "lat": "54.0", "lon": "18.0"}]
            return [{"lat": "54.0", "lon": "18.0"}]
        if "openrailrouting" in url:
            if not rail_ok:
                raise R.BladTrasy("brak")
            return {"paths": [{"points": {"coordinates": [[18.0, 54.0], [17.0, 51.0]]}}]}
        return osrm if osrm is not None else {"code": "Ok", "routes": [{"geometry": {"coordinates": [[18.0, 54.0], [17.5, 52.0], [17.0, 51.0]]}}]}
    return pobierz


def test_przebiegi_zamieniaja_kolejnosc_na_szerokosc_dlugosc():
    d = R.przebiegi("Aa1", "Bb1", serwery())
    assert d["droga"] == [[54.0, 18.0], [52.0, 17.5], [51.0, 17.0]] and d["kolej"] == [[54.0, 18.0], [51.0, 17.0]]


def test_przebiegi_bez_kolei_zostawiaja_droge():
    d = R.przebiegi("Aa2", "Bb2", serwery(rail_ok=False))
    assert d["droga"] and d["kolej"] is None


@pytest.mark.parametrize("osrm", [{}, {"code": "Ok", "routes": []}, {"code": "Ok", "routes": [{"geometry": {"coordinates": [["a", "b"]]}}]}])
def test_uszkodzona_geometria_drogi_to_none(osrm):
    assert R.przebiegi("Aa3" + str(osrm), "Bb3", serwery(osrm=osrm))["droga"] is None


def test_dlugi_przebieg_jest_przerzedzany_z_zachowaniem_koncow():
    dlugi = {"code": "Ok", "routes": [{"geometry": {"coordinates": [[18 - i / 10000, 54 - i / 10000] for i in range(5000)]}}]}
    d = R.przebiegi("Aa4", "Bb4", serwery(osrm=dlugi))["droga"]
    assert len(d) <= R.MAKS_PUNKTOW and d[0] == [54.0, 18.0] and d[-1] == [round(54 - 4999 / 10000, 5), round(18 - 4999 / 10000, 5)]


# --- aplikacja ---

def mapy(at):
    return [m.value for m in at.markdown if 'class="mapa-trasy"' in m.value]


def aplikacja():
    return AppTest.from_file(APP, default_timeout=30).run()


def test_na_starcie_nie_ma_mapy():
    assert not mapy(aplikacja())


def test_przyklad_pokazuje_mape_bez_sieci():
    at = aplikacja()
    at.button(key="pokaz_przyklad").click().run()
    assert not at.exception and len(mapy(at)) == 1
    assert "droga" in mapy(at)[0] and "kolej" in mapy(at)[0]


def test_po_zmianie_miejscowosci_stara_mapa_znika():
    at = aplikacja()
    at.button(key="pokaz_przyklad").click().run()
    at.text_input(key="dokad").set_value("Kraków").run()
    assert not mapy(at)


def test_przycisk_z_mapy_pokazuje_przebieg(monkeypatch):
    monkeypatch.setattr(R, "odleglosci", lambda a, b: (651.0, 622.0, None))
    monkeypatch.setattr(R, "odleglosc_prosta_km", lambda a, b: 540.0)
    monkeypatch.setattr(R, "przebiegi", lambda a, b: {"droga": DROGA, "kolej": KOLEJ})
    at = aplikacja()
    at.button[0].click().run()
    assert not at.exception and "Słupsk" in mapy(at)[0]


def test_blad_przebiegu_nie_psuje_odleglosci(monkeypatch):
    def zle(a, b):
        raise R.BladTrasy("brak")
    monkeypatch.setattr(R, "odleglosci", lambda a, b: (651.0, None, "Brak kolei."))
    monkeypatch.setattr(R, "odleglosc_prosta_km", lambda a, b: 540.0)
    monkeypatch.setattr(R, "przebiegi", zle)
    at = aplikacja()
    at.button[0].click().run()
    assert not at.exception and at.number_input[0].value == 651.0 and not mapy(at)


# --- tory tramwajowe: w Katowicach punkt dworca przykleja się do sieci tramwajowej, niepołączonej z koleją ---

def tory_tylko(profil_dzialajacy):
    wywolania = []

    def pobierz(url):
        if "openrailrouting" in url:
            wywolania.append(url)
            if f"profile={profil_dzialajacy}&" not in url:
                return {"message": "Connection between locations not found"}
            return {"paths": [{"distance": 130000, "points": {"coordinates": [[18.0, 54.0], [17.0, 51.0]]}}]}
        return serwery()(url)
    return pobierz, wywolania


def test_gdy_wszystkie_tory_nie_lacza_probuje_profilu_bez_tramwajow():
    pobierz, _ = tory_tylko("non_tgv")
    assert R.odleglosc_kolej_km("Tr1", "Tr2", pobierz) == 130
    assert R.przebiegi("Tr3", "Tr4", pobierz)["kolej"] == [[54.0, 18.0], [51.0, 17.0]]


def test_dzialajacy_profil_podstawowy_nie_wysyla_drugiego_zapytania():
    pobierz, wywolania = tory_tylko("all_tracks")
    assert R.odleglosc_kolej_km("Tr5", "Tr6", pobierz) == 130 and len(wywolania) == 1


def test_odmowa_serwera_torow_to_brak_polaczenia_a_nie_brak_sieci(monkeypatch):
    def odmowa(req, **k):
        raise R.urllib.error.HTTPError(req.full_url, 400, "Bad Request", {}, io.BytesIO(b'{"message":"Connection between locations not found"}'))
    monkeypatch.setattr(R.urllib.request, "urlopen", odmowa)
    assert R._pobierz("https://routing.openrailrouting.org/route?x=1")["message"].startswith("Connection")
    with pytest.raises(R.BladTrasy):
        R._pobierz("https://router.project-osrm.org/route")


def test_liczby_przykladu_to_liczby_z_routingu():
    """Zmierzone 2026-12-27 funkcjami przycisku „Oblicz odległości z mapy”, żeby kliknięcie po przykładzie nie zmieniało wyników."""
    d = M.PRZYKLAD_POKAZOWY
    assert (d["km"], d["km_rail"], d["km_lot"]) == (484.0, 476.0, 376.0)
