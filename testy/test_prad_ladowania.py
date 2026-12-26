"""Elektryczna ciężarówka liczy prąd tą samą miarą co kolej: domyślnie polski urzędowy wskaźnik CO2e, do wyboru samo spalanie (KOBiZE)."""
import io
import sys
from pathlib import Path

import pytest
from pypdf import PdfReader
from streamlit.testing.v1 import AppTest

KORZEN = Path(__file__).parent.parent
sys.path.insert(0, str(KORZEN))
from trasaco2 import model as M  # noqa: E402
from trasaco2.report import raport_pdf  # noqa: E402

P, DF = M.wczytaj_parametry()
CO2E, SPALANIE = "Polska, CO₂e (rozporządzenie)", "Polska, tylko spalanie (KOBiZE)"
ZL = dict(km_drogowe=700.0, masa_t=20.0, objetosc_m3=40.0, termin_dni=3.0, paliwo_drogowe="Elektryczny")


def _droga(**kw):
    return M.oblicz_warianty(dict(ZL, **kw), P)["Drogowy"]["co2_kg"]


def test_wspolczynnik_sieci_jest_taki_jak_dla_kolei():
    assert list(M.PRADY) == [CO2E, SPALANIE] and M.PRAD_DOMYSLNY == CO2E
    assert P["wsp_siec_pl_co2e"] == pytest.approx(M.PL_CO2E_KG_MWH / 1000, abs=1e-5)
    wiersz = DF.set_index("klucz").loc["wsp_siec_pl_co2e"]
    assert wiersz["status"].startswith("SZACUNEK") and "poz. 1439" in wiersz["zrodlo"]


@pytest.mark.parametrize("puste", [None, "", float("nan")])
def test_domyslnie_co2e_a_na_zyczenie_samo_spalanie(puste):
    assert _droga(prad_ladowania=puste) == _droga() == _droga(prad_ladowania=CO2E)
    assert _droga() / _droga(prad_ladowania=SPALANIE) == pytest.approx(P["wsp_siec_pl_co2e"] / P["wsp_siec_pl"])


def test_prad_nie_wplywa_na_diesla_i_nieznany_jest_bledem():
    assert _droga(paliwo_drogowe="Diesel", prad_ladowania=SPALANIE) == _droga(paliwo_drogowe="Diesel")
    with pytest.raises(ValueError, match="prąd"):
        _droga(prad_ladowania="atom")


@pytest.mark.parametrize("prad,fragment", [(CO2E, "urzędowy wskaźnik"), (SPALANIE, "tylko spalanie")])
def test_raport_mowi_ktorym_wskaznikiem_policzono(prad, fragment):
    z = dict(ZL, prad_ladowania=prad)
    w = M.oblicz_warianty(z, P)
    pdf = raport_pdf(z, w, M.ranking(w, dict(co2=1, koszt=1, czas=1)), dict(co2=1, koszt=1, czas=1), M.TRAKCJA_DOMYSLNA, DF, parametry=P)
    t = " ".join(" ".join(s.extract_text().split()) for s in PdfReader(io.BytesIO(pdf)).pages)
    assert fragment in t


def test_wybor_w_aplikacji_pojawia_sie_tylko_dla_ciezarowki_elektrycznej():
    at = AppTest.from_file(str(KORZEN / "app.py"), default_timeout=30).run()
    assert not [s for s in at.selectbox if s.label == "Prąd do ładowania"]
    next(s for s in at.selectbox if s.label == "Paliwo pojazdu drogowego").set_value("Elektryczny").run()
    wybor = next(s for s in at.selectbox if s.label == "Prąd do ładowania")
    przed = at.dataframe[0].value.loc["Drogowy", "CO₂e [kg]"]
    wybor.set_value(SPALANIE).run()
    assert not at.exception and at.dataframe[0].value.loc["Drogowy", "CO₂e [kg]"] < przed
