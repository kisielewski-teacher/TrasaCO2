"""Paliwo pojazdu drogowego: diesel (domyślnie) i elektryczny (GLEC Table 11 x polski wskaźnik sieci)."""
import math
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M

P, DF = M.wczytaj_parametry()
APP = str(Path(__file__).parent.parent / "app.py")
ZL = dict(km_drogowe=700, masa_t=20, objetosc_m3=0, termin_dni=None)
# GLEC v3.1 Table 11 (s. 101), kWh/tkm; 20–26 t brak w tabeli (przyjęto 12–20 t)
KWH = {"Sztywna 3,5–7,5 t": 0.44, "Sztywna 7,5–12 t": 0.34, "Sztywna 12–20 t": 0.22, "Sztywna 20–26 t": 0.22,
       "Sztywna 26–32 t": 0.16, "Zestaw do 34 t": 0.16, "Zestaw 34–40 t": 0.16}


SIEC = 0.61668   # urzędowy wskaźnik CO2e (domyślny dla ciężarówek elektrycznych)


def test_domyslnie_diesel_bez_zmian():
    w = M.oblicz_warianty(ZL, P, trakcja="elektryczna")
    assert w["Drogowy"]["co2_kg"] == pytest.approx(20 * 700 * 0.101)
    for puste in ("", None, float("nan"), "Diesel"):
        assert M.oblicz_warianty(dict(ZL, paliwo_drogowe=puste), P, trakcja="elektryczna") == w


@pytest.mark.parametrize("klasa,kwh", KWH.items())
def test_elektryczny_to_kwh_razy_siec(klasa, kwh):
    w = M.oblicz_warianty(dict(ZL, klasa_pojazdu=klasa, paliwo_drogowe="Elektryczny"), P, trakcja="elektryczna")
    assert w["Drogowy"]["co2_kg"] == pytest.approx(20 * 700 * kwh * SIEC)
    d = P["dowoz_km"]   # dowóz też jedzie wybranym pojazdem
    assert w["Intermodalny"]["co2_kg"] == pytest.approx(20 * (2 * d * kwh * SIEC + 700 * P["co2_rail_electric_kontener"]) + 2 * 20 * P["co2_transship"])
    diesel = M.oblicz_warianty(dict(ZL, klasa_pojazdu=klasa), P, trakcja="elektryczna")["Drogowy"]
    assert w["Drogowy"]["koszt_pln"] == diesel["koszt_pln"] and w["Drogowy"]["czas_dni"] == diesel["czas_dni"]


def test_elektryczny_zawsze_mniej_co2_niz_diesel_i_wartosci_skonczone():
    for k in M.KLASY_DOSTEPNE:
        for masa in (0.5, 3, 8, 13, 18, 22, 30):
            zl = dict(ZL, masa_t=masa, klasa_pojazdu=k)
            e = M.oblicz_warianty(dict(zl, paliwo_drogowe="Elektryczny"), P, trakcja="elektryczna")["Drogowy"]["co2_kg"]
            d = M.oblicz_warianty(zl, P, trakcja="elektryczna")["Drogowy"]["co2_kg"]
            assert math.isfinite(e) and 0 < e < d


def test_elektryczny_z_chlodnia_ma_podwyzke():
    a = M.oblicz_warianty(dict(ZL, paliwo_drogowe="Elektryczny"), P, trakcja="elektryczna")["Drogowy"]["co2_kg"]
    b = M.oblicz_warianty(dict(ZL, paliwo_drogowe="Elektryczny", chlodnia="tak"), P, trakcja="elektryczna")["Drogowy"]["co2_kg"]
    assert b == pytest.approx(a * P["mnoznik_chlodnia"])


@pytest.mark.parametrize("zle", ["Parowy", "diesel", 5])
def test_nieznane_paliwo_to_blad(zle):
    with pytest.raises(ValueError, match="Nieznane paliwo"):
        M.oblicz_warianty(dict(ZL, paliwo_drogowe=zle), P, trakcja="elektryczna")


def test_dane_i_kazda_klasa_ma_zuzycie():
    assert set(M.ZUZYCIE_ELEKTRYCZNE) == set(M.KLASY_POJAZDU)
    for klasa, klucz in M.ZUZYCIE_ELEKTRYCZNE.items():
        assert P[klucz] == pytest.approx(KWH[klasa])
    assert P["wsp_siec_pl"] == pytest.approx(0.553)


def test_csv_kolumna_paliwo_drogowe_i_blad():
    csv = "id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,paliwo_drogowe\n1,A,B,700,20,40,,Elektryczny\n2,A,B,700,20,40,,\n"
    wyn = M.przetworz_csv(M.wczytaj_csv(csv.encode("utf-8")), P, {"co2": 1, "koszt": 1, "czas": 1}, trakcja="elektryczna")
    assert wyn["Drogowy_co2_kg"].tolist() == pytest.approx([20 * 700 * 0.16 * SIEC, 20 * 700 * 0.101])
    zly = csv.replace("Elektryczny", "Parowy")
    with pytest.raises(ValueError, match="Wiersz 2: Nieznane paliwo"):
        M.przetworz_csv(M.wczytaj_csv(zly.encode("utf-8")), P, {"co2": 1, "koszt": 1, "czas": 1}, trakcja="elektryczna")


def test_selektor_w_aplikacji_i_raport():
    at = AppTest.from_file(APP, default_timeout=30).run()
    sb = next(s for s in at.selectbox if s.label == "Paliwo pojazdu drogowego")
    assert sb.value == "Diesel"
    sb.set_value("Elektryczny").run()
    assert not at.exception
    assert at.dataframe[0].value.loc["Drogowy", "CO₂e [kg]"] == pytest.approx(20 * 700 * 0.16 * SIEC)


@pytest.mark.parametrize("paliwo,ratio,kara", [("CNG", "wsp_paliwo_cng", True), ("LNG", "wsp_paliwo_lng", True), ("HVO", "wsp_paliwo_hvo", False)])
def test_paliwa_zastepcze_skaluja_diesla(paliwo, ratio, kara):
    # Klasa bez wartości gazu w GLEC Table 8 (zestaw do 34 t, diesel 124 g); klasy z wartościami pokrywa test_glec_droga.py.
    zl = dict(ZL, klasa_pojazdu="Zestaw do 34 t")
    oczek = 0.124 * P[ratio] * (1 + (P["kara_energetyczna_gaz"] if kara else 0))
    assert M.wspolczynnik_drogi(dict(zl, paliwo_drogowe=paliwo), P) == pytest.approx(oczek)
    w = M.oblicz_warianty(dict(zl, paliwo_drogowe=paliwo), P, trakcja="elektryczna")
    assert w["Drogowy"]["co2_kg"] == pytest.approx(20 * 700 * oczek)
    assert w["Drogowy"]["koszt_pln"] == pytest.approx(M.oblicz_warianty(zl, P, trakcja="elektryczna")["Drogowy"]["koszt_pln"])


def test_stosunki_paliw_zgodne_z_defra():
    P, _ = M.wczytaj_parametry()
    assert P["wsp_paliwo_cng"] == pytest.approx(0.24397 / 0.33097, abs=1e-4)
    assert P["wsp_paliwo_lng"] == pytest.approx(0.27648 / 0.33097, abs=1e-4)
    assert P["wsp_paliwo_hvo"] == pytest.approx(0.06294 / 0.33097, abs=1e-4)
    assert P["wsp_paliwo_hvo"] < P["wsp_paliwo_cng"] < P["wsp_paliwo_lng"] < 1
