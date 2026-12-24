"""Przecinek dziesiętny w tym, co widzi użytkownik, oraz skrócona tabela źródeł w raportach PDF."""
import io
import itertools
import re
import sys
from pathlib import Path

import pytest
from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M
from trasaco2.report import raport_pdf, raport_zbiorczy_pdf

P, DF = M.wczytaj_parametry()
WAGI = dict(co2=5, koszt=3, czas=2)
NBSP = "\u00a0"


@pytest.mark.parametrize("x,miejsca,znak,oczekiwane", [
    (0, 0, False, "0"), (1.5, 1, False, "1,5"), (1234567.891, 2, False, f"1{NBSP}234{NBSP}567,89"),
    (-23.94, 1, False, "-23,9"), (43.9, 1, True, "+43,9"), (-9982, 0, True, f"-9{NBSP}982"), (0.101, 3, False, "0,101")])
def test_liczba_po_polsku(x, miejsca, znak, oczekiwane):
    assert M.liczba_pl(x, miejsca, znak) == oczekiwane


def zlecenie(**kw):
    z = dict(skad="Słupsk", dokad="Katowice", km_drogowe=700.0, masa_t=20.5, objetosc_m3=40.0, termin_dni=10.0)
    z.update(kw)
    return z


def _pdf(z, trakcja="elektryczna", **kw):
    w = M.oblicz_warianty(z, P, trakcja)
    return raport_pdf(z, w, M.ranking(w, WAGI), WAGI, trakcja, DF, "", {"Drogowy": (1000.0, -2.5)}, P, **kw)


def _strony(pdf):
    return [s.extract_text() for s in PdfReader(io.BytesIO(pdf)).pages]


def test_wynik_w_raporcie_ma_przecinek_dziesietny():
    wynik = _strony(_pdf(zlecenie()))[0]
    przed_zrodlami = wynik.split("Współczynniki, źródła")[0]
    assert "20,50 t" in przed_zrodlami
    assert not re.findall(r"(?<![\d.])\d+\.\d+(?![\d.])(?= ?(?:kg|t\b|m³|%|dni))", przed_zrodlami)
    assert "-2,5%" in "".join(_strony(_pdf(zlecenie())))


def test_raport_zbiorczy_ma_przecinek_dziesietny():
    import pandas as pd
    df = pd.DataFrame([dict(id=1, skad="A", dokad="B", km_drogowe=900, masa_t=20, objetosc_m3=10, termin_dni=15, bocznica="tak")])
    wyn = M.przetworz_csv(df, P, WAGI)
    sc, ile = M.scenariusz(wyn, "Intermodalny", 0.0, [])
    t = "".join(_strony(raport_zbiorczy_pdf(sc, ile, "Intermodalny", 0.0, [], "elektryczna", WAGI, DF, P, "", wyn)))
    przed = t.split("Współczynniki, źródła")[0]
    assert re.search(r"-\d+,\d%", przed) and not re.search(r"\d\.\d%", przed) and not re.search(r"\d\.\d →", przed)


# --- skrócona tabela źródeł ---
ZLECENIA = [
    zlecenie(),
    zlecenie(chlodnia=True, czynnik_chlodniczy="R-404A", bocznica_nadawca=True, lotnisko=True, droga_wodna=True, port_morski=True),
    zlecenie(paliwo_drogowe="Elektryczny", klasa_pojazdu=M.KLASA_AUTO, masa_t=4, powrot_pojazdu=M.POWROT_PUSTY, kierowcy=2),
    zlecenie(paliwo_drogowe="LNG", km_drogowe=2400, statek_morski=list(M.STATKI_MORSKIE)[2], ladunek_kolej=M.LADUNKI_KOLEJ[3], km_lotnicze=300),
]


@pytest.mark.parametrize("z,trakcja", list(itertools.product(ZLECENIA, ["elektryczna", list(M.TRAKCJE)[-1]])))
def test_pominiety_parametr_nie_wplywa_na_wynik(z, trakcja):
    uzyte = M.uzyte_parametry([z], P, trakcja)
    assert uzyte and uzyte <= set(P)
    zepsute = {k: (v if k in uzyte else v * 7 + 3) for k, v in P.items()}
    assert M.oblicz_warianty(z, zepsute, trakcja) == M.oblicz_warianty(z, P, trakcja)


def test_uzyte_parametry_dla_wierszy_z_csv_z_brakami():
    import pandas as pd
    df = pd.DataFrame([dict(id=1, skad="A", dokad="B", km_drogowe=900, masa_t=20, objetosc_m3=None, termin_dni=None, km_lotnicze=None),
                       dict(id=2, skad="A", dokad="C", km_drogowe=300, masa_t=2, objetosc_m3=5, termin_dni=3, km_lotnicze=250)])
    wyn = M.przetworz_csv(df, P, WAGI)
    uzyte = M.uzyte_parametry(wyn.to_dict("records"), P)
    assert "koszt_road" in uzyte and len(uzyte) < len(P) / 2


def test_raport_jest_domyslnie_krotki_a_pelny_na_zyczenie():
    krotki, pelny = _strony(_pdf(zlecenie())), _strony(_pdf(zlecenie(), pelne_zrodla=True))
    assert len(krotki) <= 8 < len(pelny)
    t = " ".join(" ".join(s.split()) for s in krotki)
    assert "użytych w obliczeniu" in t and "Pełna tabela" in t
    assert "masowiec powyżej 200" not in t
