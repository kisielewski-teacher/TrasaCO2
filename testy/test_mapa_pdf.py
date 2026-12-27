"""Mapa trasy w raporcie PDF: te same przebiegi co na ekranie, a bez nich raport wygląda jak dotąd."""
import io
import sys
from pathlib import Path

import pytest
from pypdf import PdfReader
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import mapa, model as M, report as R  # noqa: E402

APP = str(Path(__file__).parent.parent / "app.py")
PODPIS = "autorzy OpenStreetMap"


def pdf(trasy=None, **zmiany):
    P, df = M.wczytaj_parametry()
    zl = dict(dict(skad="Gdańsk", dokad="Wrocław", km_drogowe=550, masa_t=24, objetosc_m3=60, termin_dni=5), **zmiany)
    wagi = {"co2": 5, "koszt": 3, "czas": 2}
    w = M.oblicz_warianty(zl, P)
    return R.raport_pdf(zl, w, M.ranking(w, wagi), wagi, M.TRAKCJA_DOMYSLNA, df, "Klient", None, P, mapa=trasy)


def tekst(dane):
    return " ".join("".join(s.extract_text() for s in PdfReader(io.BytesIO(dane)).pages).split())


def test_bez_przebiegow_nie_ma_mapy():
    assert PODPIS not in tekst(pdf())


def test_mapa_z_legenda_i_podpisem():
    t = tekst(pdf(mapa.przyklad()))
    for napis in ("Mapa trasy", PODPIS, "Natural Earth", "droga", "kolej"):
        assert napis in t, napis


def test_sama_droga_bez_kolei_w_legendzie():
    d = mapa.rysunek_pdf("A", "B", mapa.przyklad()["droga"], None)
    napisy = [x.text for x in d.contents if hasattr(x, "text")]
    assert "droga" in napisy and "kolej" not in napisy and "A" in napisy and "B" in napisy


def test_rysunek_miesci_sie_w_ramce_i_na_stronie():
    d = mapa.rysunek_pdf("Gdańsk", "Lizbona", [[54.35, 18.65], [38.72, -9.14]], None)
    assert d.width <= 510 and d.height <= 400
    linia = next(x for x in d.contents if type(x).__name__ == "PolyLine")
    p = linia.points
    assert all(0 <= x <= d.width for x in p[::2]) and all(0 <= y <= d.height for y in p[1::2])


def test_polnoc_jest_u_gory():
    linia = next(x for x in mapa.rysunek_pdf("A", "B", [[54.35, 18.65], [51.1, 17.0]], None).contents if type(x).__name__ == "PolyLine")
    x0, y0, x1, y1 = linia.points
    assert y0 > y1 and x0 > x1      # w PDF oś Y rośnie w górę


@pytest.mark.parametrize("zle", [{}, {"droga": None, "kolej": None}, {"droga": [["a", 1]], "kolej": []}])
def test_uszkodzone_przebiegi_nie_psuja_raportu(zle):
    assert PODPIS not in tekst(pdf(zle))


def test_dziwne_nazwy_miejscowosci_w_rysunku():
    assert "<b>&" in tekst(pdf(mapa.przyklad(), skad="<b>&", dokad='"x'))


def przekazane(monkeypatch, zmien=None):
    wywolania = []
    prawdziwy = R.raport_pdf

    def szpieg(*a, **k):
        wywolania.append(k.get("mapa"))
        return prawdziwy(*a, **k)
    monkeypatch.setattr(R, "raport_pdf", szpieg)
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button(key="pokaz_przyklad").click().run()
    if zmien:
        zmien(at)
    assert not at.exception
    return wywolania[-1]


def test_aplikacja_przekazuje_mape_do_raportu(monkeypatch):
    assert przekazane(monkeypatch)["droga"] == mapa.przyklad()["droga"]


def test_po_zmianie_miejscowosci_raport_nie_ma_starej_mapy(monkeypatch):
    assert przekazane(monkeypatch, lambda at: at.text_input(key="dokad").set_value("Kraków").run()) is None


def test_mapa_miesci_sie_na_pierwszej_stronie_pod_zleceniem():
    strony = PdfReader(io.BytesIO(pdf(mapa.przyklad()))).pages
    assert "Mapa trasy" in strony[0].extract_text()
