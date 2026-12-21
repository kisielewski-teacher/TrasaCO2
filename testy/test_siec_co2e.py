"""Trakcja „elektryczna (Polska, CO₂e)”: urzędowy wskaźnik 171,3 gCO2eq/MJ (Dz.U. 2024 poz. 1439) zamiast CO2 z KOBiZE."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M
from trasaco2.report import raport_pdf

P, DF = M.wczytaj_parametry()
D = DF.set_index("klucz")
T = "elektryczna (Polska, CO₂e)"
ZL = dict(km_drogowe=700, masa_t=20, objetosc_m3=0, termin_dni=None, bocznica_nadawca=True, bocznica_odbiorca=True, skad="A", dokad="B")


def test_wskaznik_z_rozporzadzenia():
    assert M.ROZPORZADZENIE_PL_G_MJ == 171.3 and M.PL_CO2E_KG_MWH == pytest.approx(616.68)
    assert M.PL_CO2E_KG_MWH > M.KOBIZE_PL_KG_MWH   # CO2e z rozporządzenia jest wyższe niż samo CO2 z KOBiZE


@pytest.mark.parametrize("klucz,wytw,straty", [("co2_rail_electric_pl_co2e", 11.0, 0.4), ("co2_rail_electric_pl_co2e_kontener", 10.3, 0.4)])
def test_wspolczynniki_bazowe_ze_wzoru(klucz, wytw, straty):
    assert P[klucz] == pytest.approx((wytw * 616.68 / 356.4 + straty) / 1000, abs=5e-5)
    assert D.loc[klucz, "status"].startswith("SZACUNEK") and "1439" in D.loc[klucz, "zrodlo"]


def test_kolejnosc_ue_kobiz_co2e_diesel_dla_kazdego_ladunku_i_klucze_sa():
    for l in M.LADUNKI_KOLEJ:
        w = {t: P[M.klucz_kolej(l, t)] for t in M.TRAKCJE}
        assert w["elektryczna"] < w["elektryczna (Polska)"] < w[T], l
    for slug in M.LADUNKI_DODATKOWE["slug"]:
        assert P[f"co2_rail_{slug}_electric_pl_co2e"] > P[f"co2_rail_{slug}_electric_pl"]
        assert D.loc[f"co2_rail_{slug}_electric_pl_co2e", "status"].startswith("SZACUNEK")


def test_wszystkie_warianty_licza_sie_dla_nowej_trakcji_i_kolej_nadal_lepsza_niz_droga():
    for l in M.LADUNKI_KOLEJ:
        w = M.oblicz_warianty(dict(ZL, ladunek_kolej=l), P, T)
        assert 0 < w["Kolejowy"]["co2_kg"] < w["Drogowy"]["co2_kg"] and w["Intermodalny"]["co2_kg"] > 0


def test_wynik_kolejowy_to_masa_km_wspolczynnik():
    w = M.oblicz_warianty(ZL, P, T)
    assert w["Kolejowy"]["co2_kg"] == pytest.approx(20 * 700 * P["co2_rail_electric_pl_co2e"])


def test_raport_pdf_i_csv_dzialaja_z_nowa_trakcja():
    from io import BytesIO
    from pypdf import PdfReader
    w = M.oblicz_warianty(ZL, P, T)
    pdf = raport_pdf(ZL, w, M.ranking(w, {"co2": 1, "koszt": 1, "czas": 1}), {"co2": 1, "koszt": 1, "czas": 1}, T, DF, parametry=P)
    assert "CO₂e" in "".join(p.extract_text() for p in PdfReader(BytesIO(pdf)).pages)
    csv = "id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,bocznica\n1,A,B,700,20,40,,tak\n"
    wyn = M.przetworz_csv(M.wczytaj_csv(csv.encode("utf-8")), P, {"co2": 1, "koszt": 1, "czas": 1}, T)
    assert wyn["Kolejowy_co2_kg"].iloc[0] == pytest.approx(20 * 700 * P["co2_rail_electric_pl_co2e"])
