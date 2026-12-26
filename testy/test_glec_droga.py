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
