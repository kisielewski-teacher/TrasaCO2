"""Testy danych w data/parametry.csv: współczynniki zgodne z oryginałem GLEC i kompletne opisy."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M

P, DF = M.wczytaj_parametry()
D = DF.set_index("klucz")

# Wartości odczytane z oryginału: GLEC Framework v3.1 (Smart Freight Centre, 2024), Module 2.
GLEC = {"co2_road": 0.101,           # Table 8, Artic Truck 34-40 t GVW, Average/mixed, Diesel: WTW 101 g CO2e/t-km
        "co2_rail_diesel": 0.0307,   # Table 4, European rail diesel traction, Average/mixed: WTW 30.7
        "co2_rail_electric": 0.0115,  # Table 5, European rail electric traction, Average/mixed, total 11.5 (2024 EU mix)
        "co2_rail_diesel_kontener": 0.0285,    # Table 4, Container: WTW 28.5
        "co2_rail_electric_kontener": 0.0107,  # Table 5, Container: total 10.7 (0.4 + 10.3)
        "co2_transship": 1.3}        # Table 3, Transshipment hubs, ambient: 1.3 kg CO2e/t (mediana, n = 99)


@pytest.mark.parametrize("klucz,wartosc", GLEC.items())
def test_wspolczynnik_zgodny_z_oryginalem_glec(klucz, wartosc):
    assert P[klucz] == pytest.approx(wartosc)
    assert "GLEC Framework v3.1" in D.loc[klucz, "zrodlo"] and "Table" in D.loc[klucz, "zrodlo"]
    assert D.loc[klucz, "status"].startswith("ZWERYFIKOWANO")


def test_zweryfikowane_wiersze_nie_cytuja_zrodel_wtornych():
    for klucz in GLEC:
        assert "greencalculus" not in D.loc[klucz, "zrodlo"].lower()


def test_kazdy_parametr_ma_pelny_opis():
    for kolumna in ("opis", "zrodlo", "rok", "zalozenia", "status", "jednostka"):
        assert DF[kolumna].astype(str).str.strip().str.len().gt(0).all(), kolumna
    assert (DF["wartosc"] > 0).all()
    assert DF["klucz"].is_unique


def test_status_ma_znany_prefiks():
    znane = ("ZWERYFIKOWANO", "SZACUNEK", "PRZYKŁAD", "DO WERYFIKACJI")
    zle = DF[~DF["status"].str.startswith(znane)]
    assert zle.empty, list(zle["klucz"])


def test_kolejnosc_intensywnosci_droga_diesel_elektryczna():
    assert P["co2_road"] > P["co2_rail_diesel"] > P["co2_rail_electric"]
    assert P["co2_rail_electric"] < P["co2_rail_electric_pl"] < P["co2_rail_diesel"]


def test_polski_miks_to_szacunek_z_adnotacja_do_weryfikacji():
    st = D.loc["co2_rail_electric_pl", "status"]
    assert st.startswith("SZACUNEK") and "WERYFIKACJI" in st


def test_polski_miks_kontenerowy_to_ta_sama_formula_co_dla_sredniej():
    assert P["co2_rail_electric_pl_kontener"] == pytest.approx((10.3 * 553 / 356.4 + 0.4) / 1000, abs=5e-5)
    assert P["co2_rail_electric_kontener"] < P["co2_rail_electric_pl_kontener"] < P["co2_rail_diesel_kontener"]
    assert D.loc["co2_rail_electric_pl_kontener", "status"].startswith("SZACUNEK")


@pytest.mark.parametrize("klucz", ["co2_rail_electric_pl", "co2_rail_electric_pl_kontener"])
def test_polski_miks_cytuje_oryginal_kobize_a_nie_wyszukiwarke(klucz):
    zrodlo = D.loc[klucz, "zrodlo"]
    assert "KOBiZE" in zrodlo and "Tabela 2" in zrodlo and "553" in zrodlo and "dokumenty.kobize.pl" in zrodlo
    assert "wyszukiwark" not in zrodlo.lower()
    assert "upstream" in D.loc[klucz, "status"]   # nadal dolne oszacowanie: brak emisji upstream
