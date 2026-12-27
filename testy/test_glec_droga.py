"""Współczynniki drogowe przepisane z oryginału GLEC v3.1, Module 2: Table 8 (s. 100) i Table 11 (s. 101)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M  # noqa: E402

P, DF = M.wczytaj_parametry()
# Diesel, Average/mixed, WTW [g CO2e/tkm]
TABLE_8 = {"co2_road": 101, "co2_road_artic_do34": 124, "co2_road_rigid_26_32": 125, "co2_road_rigid_20_26": 139,
           "co2_road_rigid_12_20": 191, "co2_road_rigid_7_12": 223, "co2_road_rigid_3_7": 335}
# Electric, Average/mixed [kWh/tkm]
TABLE_11 = {"kwh_road_el_3_7": 0.44, "kwh_road_el_7_12": 0.34, "kwh_road_el_12_20": 0.22, "kwh_road_el_26_40": 0.16}
ADRES = "knowledgeplatform.ecta.com/wp-content/uploads/2024/10/GLEC_FRAMEWORK_v3_23_10_24_B.pdf"


def test_diesel_zgodny_z_table_8():
    assert {k: round(P[k] * 1000) for k in TABLE_8} == TABLE_8


def test_elektryczne_zgodne_z_table_11_i_oznaczone_jako_sprawdzone():
    assert {k: P[k] for k in TABLE_11} == TABLE_11
    for klucz in TABLE_11:
        assert DF.set_index("klucz").loc[klucz, "status"].startswith("ZWERYFIKOWANO w oryginale"), klucz


def test_adres_oryginalu_glec_jest_pelny():
    z = DF[DF["zrodlo"].str.contains("GLEC_FRAMEWORK", regex=False)]["zrodlo"]
    assert len(z) > 20
    assert not [t for t in z if ADRES not in t]


# CNG i LNG (silnik iskrowy), Average/mixed, WTW [g CO2e/tkm]: tylko klasy, dla których Table 8 podaje wartość.
GAZ = {("CNG", "Sztywna 3,5–7,5 t"): 317, ("CNG", "Sztywna 7,5–12 t"): 211, ("CNG", "Sztywna 12–20 t"): 181, ("CNG", "Sztywna 20–26 t"): 136,
       ("CNG", "Zestaw 34–40 t"): 98, ("LNG", "Sztywna 20–26 t"): 152, ("LNG", "Zestaw 34–40 t"): 102}


def _wsp(paliwo, klasa):
    return M.wspolczynnik_drogi(dict(km_drogowe=100, masa_t=10, paliwo_drogowe=paliwo, klasa_pojazdu=klasa), P)


@pytest.mark.parametrize("paliwo_klasa,g", GAZ.items(), ids=str)
def test_gaz_z_table_8(paliwo_klasa, g):
    assert _wsp(*paliwo_klasa) == pytest.approx(g / 1000)


@pytest.mark.parametrize("paliwo", ["CNG", "LNG"])
def test_klasy_bez_wartosci_glec_maja_proporcje_gaz_do_diesla_z_zestawu_34_40(paliwo):
    proporcja = GAZ[(paliwo, "Zestaw 34–40 t")] / TABLE_8["co2_road"]
    klasy = [k for k in M.KLASY_POJAZDU if (paliwo, k) not in GAZ]
    assert "Zestaw do 34 t" in klasy
    for klasa in klasy:
        assert _wsp(paliwo, klasa) == pytest.approx(P[M.KLASY_POJAZDU[klasa]] * proporcja), klasa


def test_uzyte_wartosci_gazu_trafiaja_do_zrodel_raportu():
    z = dict(km_drogowe=100, masa_t=10, objetosc_m3=0, termin_dni=None, paliwo_drogowe="LNG", klasa_pojazdu="Zestaw 34–40 t")
    assert "co2_road_lng" in M.uzyte_parametry([z], P)
