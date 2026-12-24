"""Układ raportów PDF i poprawność polskich tekstów w tabeli źródeł."""
import io
import re
import sys
from pathlib import Path

import pytest
from pypdf import PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import Canvas

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M
from trasaco2.report import raport_pdf, raport_zbiorczy_pdf

P, DF = M.wczytaj_parametry()
WAGI = dict(co2=5, koszt=3, czas=2)
DLUGA = "Sękowo-Gorzków Wielkopolski Dolny, województwo warmińsko-mazurskie, Polska"


@pytest.fixture
def napisy(monkeypatch):
    """Zbiera (tekst, prawa krawędź w punktach) z każdego napisu rysowanego wprost na stronie (komórki tabel bez zawijania)."""
    zebrane = []
    oryginal = Canvas.drawString

    def drawString(self, x, y, tekst, *a, **kw):
        lewa = self.absolutePosition(x, y)[0]
        zebrane.append((tekst, lewa + pdfmetrics.stringWidth(tekst, self._fontname, self._fontsize)))
        return oryginal(self, x, y, tekst, *a, **kw)

    monkeypatch.setattr(Canvas, "drawString", drawString)
    return zebrane


def _pojedynczy(walidacja=None, **kw):
    z = dict(skad="Słupsk", dokad="Katowice", km_drogowe=700.0, masa_t=20.0, objetosc_m3=40.0, termin_dni=10.0)
    z.update(kw)
    w = M.oblicz_warianty(z, P)
    return raport_pdf(z, w, M.ranking(w, WAGI), WAGI, "elektryczna", DF, "Firma", walidacja, P)


def test_dlugie_nazwy_miejscowosci_nie_wychodza_poza_margines(napisy):
    _pojedynczy(skad=DLUGA, dokad=DLUGA)
    za_daleko = [t for t, prawa in napisy if prawa > A4[0] - 15 * mm + 1]
    assert not za_daleko, za_daleko


def _czcionki(pdf):
    """{fragment tekstu: nazwa czcionki} z pierwszych dwóch stron."""
    wynik = {}

    def odwiedz(tekst, cm, tm, czcionka, rozmiar):
        if tekst.strip() and czcionka:
            wynik.setdefault(tekst.strip(), str(czcionka.get("/BaseFont", "")))

    for s in PdfReader(io.BytesIO(pdf)).pages[:2]:
        s.extract_text(visitor_text=odwiedz)
    return wynik


def test_pierwszy_wiersz_tabel_bez_naglowka_nie_jest_pogrubiony():
    f = _czcionki(_pojedynczy())
    for tekst in ("Trasa", "Słupsk - Katowice"):
        assert "Bold" not in f[tekst], (tekst, f[tekst])
    drzewa = [c for t, c in f.items() if t.startswith("drzewa rosnące")]
    assert drzewa and "Bold" not in drzewa[0]
    assert "Bold" in f["Wariant"]  # prawdziwy nagłówek zostaje pogrubiony


def test_tabela_zrodel_nie_zostawia_pustej_strony_przed_soba():
    strony = [s.extract_text() for s in PdfReader(io.BytesIO(_pojedynczy({"Drogowy": (1000.0, 2.0)}))).pages]
    strona = next(t for t in strony if "Współczynniki, źródła i założenia" in t)
    assert not strona.lstrip().startswith("Współczynniki"), "tabela źródeł zaczyna się od nowej kartki"


def test_statusy_w_tabeli_zrodel_nie_lamia_sie_w_srodku_slowa():
    t = "\n".join(s.extract_text() for s in PdfReader(io.BytesIO(_pojedynczy())).pages)
    assert not re.search(r"ZWERYFIKOWAN\s*\n\s*O\b", t)


def test_ostrzezenia_w_raporcie_zbiorczym_sa_w_tabeli_z_numerem_zlecenia():
    import pandas as pd
    df = pd.DataFrame([dict(id=i, skad="A", dokad=f"B{i}", km_drogowe=60 + i, masa_t=5, objetosc_m3=10, termin_dni=5) for i in range(1, 4)])
    wyn = M.przetworz_csv(df, P, WAGI)
    sc, ile = M.scenariusz(wyn, "Intermodalny", 0.0, [])
    pdf = raport_zbiorczy_pdf(sc, ile, "Intermodalny", 0.0, [], "elektryczna", WAGI, DF, P, "", wyn)
    t = "\n".join(s.extract_text() for s in PdfReader(io.BytesIO(pdf)).pages)
    assert "Ostrzeżenia" in t and "Uwaga" in t and "Trasa (61 km)" in t
    assert "Zlecenie 1 (A - B1):" not in t


# Formy bez polskich znaków, które kiedyś były w opisach parametrów.
BEZ_OGONKOW = re.compile(
    r"\b(ciezarowk\w*|domyslna|intensywnosc|wartosc\w*|obciazenie|ladunk\w*|ladunek|sredni\w?|przeladun\w*|przewoznik\w*|uzytkownik\w*|"
    r"oryginal|zrodl\w*|predkosc|odleglosc\w*|emisyjnosci|zegluga|srodladow\w*|wskaznik\w*|rozporzadzeni\w*|zuzycie|zalozeni\w*|PRZYKLAD|"
    r"oplata|zalaczniki\w*|wlasn\w*|przyblizenie|powyzej|ponizej|pojazdow|przedzial\w*)\b", re.I)


def test_opisy_parametrow_maja_polskie_znaki():
    _, df2 = M.z_nadpisaniami(P, DF, {"koszt_road": P["koszt_road"] + 1})
    bledy = set()
    for kol in ("opis", "zrodlo", "zalozenia", "status"):
        for v in df2[kol].astype(str):
            bez_adresow = re.sub(r"\S*(\.pdf|\.com|\.eu|\.pl/|_)\S*", "", v)
            bledy |= {m.group(0) for m in BEZ_OGONKOW.finditer(bez_adresow)}
    assert not bledy, sorted(bledy)
