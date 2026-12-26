"""Wyciek czynnika chłodniczego z agregatu chłodni (GLEC v3.1 Module 3, Table 1 s. 111 i Table 2 s. 112)."""
import io
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M
from trasaco2.report import raport_pdf

P, DF = M.wczytaj_parametry()
D = DF.set_index("klucz")
APP = str(Path(__file__).parent.parent / "app.py")
WAGI = {"co2": 1, "koszt": 1, "czas": 1}
ZL = dict(km_drogowe=700, masa_t=20, objetosc_m3=0, termin_dni=None, bocznica=True, lotnisko=True, droga_wodna=True, port_morski=True, chlodnia="tak")
GWP = {"R-404A": 4728.0, "R-452A": 2291.6, "R-449A": 1504.5, "R-448A": 1494.4, "R-134a": 1530.0, "R-744 (CO₂)": 1.0}
DROGA = {"Drogowy": 700, "Kolejowy": 0, "Kolej z dowozem": 50, "Intermodalny": 100, "Lotniczy": 100, "Wodny śródlądowy": 100, "Morski": 100}


def test_parametry_zgodne_z_glec():
    assert P["ch_naczepa_kg"] == 5.5 and P["ch_wyciek_rok"] == pytest.approx(0.325)
    assert P["ch_naczepa_kg"] * P["ch_wyciek_rok"] == pytest.approx(1.7875)
    assert D.loc["godz_chlodni_rok", "status"].startswith("PRZYKŁAD")
    for nazwa, g in GWP.items():
        k = M.CZYNNIKI[nazwa]
        assert P[k] == pytest.approx(g) and "Table 2" in D.loc[k, "zrodlo"] and D.loc[k, "status"].startswith("ZWERYFIKOWANO")
    assert set(M.CZYNNIKI) == {M.CZYNNIK_POMIN, *GWP}


@pytest.mark.parametrize("nazwa", GWP)
def test_wyciek_dodaje_emisje_tylko_na_czesci_drogowej(nazwa):
    bez = M.oblicz_warianty(ZL, P)
    z = M.oblicz_warianty(dict(ZL, czynnik_chlodniczy=nazwa), P)
    for n, km in DROGA.items():
        oczek = 1.7875 * GWP[nazwa] * (km / P["predkosc_road"]) / P["godz_chlodni_rok"]
        assert z[n]["co2_kg"] - bez[n]["co2_kg"] == pytest.approx(oczek)
        assert z[n]["koszt_pln"] == bez[n]["koszt_pln"] and z[n]["czas_dni"] == bez[n]["czas_dni"]


def test_pominiecie_i_brak_chlodni_nie_zmieniaja_wynikow():
    assert M.oblicz_warianty(dict(ZL, czynnik_chlodniczy=M.CZYNNIK_POMIN), P) == M.oblicz_warianty(ZL, P)
    bez_chlodni = dict(ZL, chlodnia=False)
    assert M.oblicz_warianty(dict(bez_chlodni, czynnik_chlodniczy="R-404A"), P) == M.oblicz_warianty(bez_chlodni, P)


def test_wlasnosci_gwp_i_dlugosc_trasy():
    ko = lambda cz, km: M.oblicz_warianty(dict(ZL, km_drogowe=km, czynnik_chlodniczy=cz), P)["Drogowy"]["co2_kg"]  # noqa: E731
    assert ko("R-404A", 700) > ko("R-134a", 700) > ko("R-744 (CO₂)", 700) > M.oblicz_warianty(ZL, P)["Drogowy"]["co2_kg"]
    assert ko("R-404A", 1400) - M.oblicz_warianty(dict(ZL, km_drogowe=1400), P)["Drogowy"]["co2_kg"] == pytest.approx(
        2 * (ko("R-404A", 700) - M.oblicz_warianty(ZL, P)["Drogowy"]["co2_kg"]))


def test_nieznany_czynnik_csv_i_raport():
    with pytest.raises(ValueError, match="Nieznany czynnik chłodniczy"):
        M.oblicz_warianty(dict(ZL, czynnik_chlodniczy="R-999"), P)
    nagl = "id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,chlodnia,czynnik_chlodniczy\n"
    wyn = M.przetworz_csv(M.wczytaj_csv((nagl + "1,A,B,700,20,40,,tak,R-404A\n2,A,B,700,20,40,,tak,\n").encode()), P, WAGI)
    assert wyn.loc[0, "Drogowy_co2_kg"] > wyn.loc[1, "Drogowy_co2_kg"]
    from pypdf import PdfReader
    zl = dict(ZL, skad="A", dokad="B", czynnik_chlodniczy="R-404A")
    w = M.oblicz_warianty(zl, P)
    t = " ".join(" ".join(p.extract_text().split()) for p in PdfReader(io.BytesIO(raport_pdf(zl, w, M.ranking(w, WAGI), WAGI, "elektryczna", DF, parametry=P))).pages)
    assert "z wyciekiem czynnika R-404A" in t


def test_pole_w_aplikacji():
    at = AppTest.from_file(APP, default_timeout=60).run()
    pole = next(s for s in at.selectbox if s.label.startswith("Czynnik chłodniczy"))
    assert pole.disabled
    next(c for c in at.checkbox if c.label.startswith("Transport w kontrolowanej")).check().run()
    przed = at.dataframe[0].value.loc["Drogowy", "CO₂e [kg]"]
    next(s for s in at.selectbox if s.label.startswith("Czynnik chłodniczy")).set_value("R-404A").run()
    assert not at.exception and at.dataframe[0].value.loc["Drogowy", "CO₂e [kg]"] > przed
