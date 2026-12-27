"""Stały koszt obsługi bocznicy: bez niego kolej od bocznicy do bocznicy wygrywała z drogą nawet na 1 km."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M

P, DF = M.wczytaj_parametry()
ZL = dict(km_drogowe=500, km_kolejowe=480, masa_t=20, objetosc_m3=40, termin_dni=None,
          bocznica_nadawca=True, bocznica_odbiorca=True)


@pytest.mark.parametrize("zmiany,wariant,bocznic", [({}, "Kolejowy", 2), (dict(bocznica_odbiorca=False), "Kolej z dowozem", 1),
                                                    ({}, "Intermodalny", 0), ({}, "Drogowy", 0)])
def test_oplata_za_kazda_uzyta_bocznice(zmiany, wariant, bocznic):
    z = dict(ZL, **zmiany)
    bez = M.oblicz_warianty(z, dict(P, koszt_bocznica=0.0), "elektryczna")[wariant]
    za = M.oblicz_warianty(z, dict(P, koszt_bocznica=10.0), "elektryczna")[wariant]
    assert za["koszt_pln"] - bez["koszt_pln"] == pytest.approx(bocznic * 20 * 10.0)
    assert (za["co2_kg"], za["czas_h"] if "czas_h" in za else za["czas_dni"]) == (bez["co2_kg"], bez["czas_h"] if "czas_h" in bez else bez["czas_dni"])


def test_kolej_nie_wygrywa_kosztem_na_bardzo_krotkiej_trasie():
    prog = M.progi_oplacalnosci(ZL, P, trakcja="elektryczna")["Kolejowy"]["koszt"]
    assert 100 < prog < 500


def test_stawke_mozna_nadpisac_i_jest_oznaczona_jako_przyklad():
    assert "koszt_bocznica" in M.NADPISYWALNE
    assert DF.set_index("klucz").loc["koszt_bocznica", "status"].startswith("PRZYKŁAD")
