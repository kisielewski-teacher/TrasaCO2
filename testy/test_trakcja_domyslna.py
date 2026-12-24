"""Domyślna trakcja kolejowa to polski miks energii (CO2e), a szkic ESG nazywa źródło zgodnie z wybraną trakcją."""
import inspect
import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

KORZEN = Path(__file__).parent.parent
sys.path.insert(0, str(KORZEN))
sys.path.insert(0, str(KORZEN / "walidacja"))
import porownaj  # noqa: E402
from trasaco2 import model as M  # noqa: E402
from trasaco2.report import szablon_esg_md  # noqa: E402

DOMYSLNA = "elektryczna (Polska, CO₂e)"
P, DF = M.wczytaj_parametry()


def test_aplikacja_startuje_z_polskim_miksem():
    at = AppTest.from_file(str(KORZEN / "app.py"), default_timeout=30).run()
    assert at.radio[0].value == DOMYSLNA
    assert list(at.radio[0].options) == list(M.TRAKCJE)


@pytest.mark.parametrize("funkcja", [M.oblicz_warianty, M.progi_oplacalnosci, M.ostrzezenia, M.uzyte_parametry, M.przetworz_csv, porownaj.porownaj])
def test_funkcje_maja_te_sama_domyslna_trakcje(funkcja):
    assert M.TRAKCJA_DOMYSLNA == DOMYSLNA
    assert inspect.signature(funkcja).parameters["trakcja"].default == DOMYSLNA


@pytest.mark.parametrize("trakcja,jest,nie_ma", [
    ("elektryczna", ["średni miks energii elektrycznej UE"], ["KOBiZE", "poz. 1439"]),
    ("elektryczna (Polska)", ["KOBiZE", "niedoszacowane"], ["poz. 1439"]),
    (DOMYSLNA, ["poz. 1439"], ["KOBiZE"]),
    ("spalinowa", ["olej napędowy"], ["KOBiZE", "poz. 1439"])])
def test_szkic_esg_podaje_zrodlo_zgodne_z_trakcja(trakcja, jest, nie_ma):
    df = pd.DataFrame([dict(id=1, skad="A", dokad="B", km_drogowe=900, masa_t=20, objetosc_m3=10, termin_dni=15, bocznica="tak")])
    wyn = M.przetworz_csv(df, P, dict(co2=5, koszt=3, czas=2), trakcja)
    sc, _ = M.scenariusz(wyn, "Kolejowy")
    md = szablon_esg_md(sc, wyn, trakcja, DF)
    metodyka = md.split("## Metodyka")[1].split("## Jakość")[0]
    assert all(s in metodyka for s in jest), metodyka
    assert not any(s in metodyka for s in nie_ma), metodyka
