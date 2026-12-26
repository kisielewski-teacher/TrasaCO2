"""Klasa pojazdu drogowego (GLEC v3.1 Table 8): wartości z oryginału, wybór w modelu, CSV i aplikacji."""
import io
import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M
from trasaco2.report import raport_pdf

P, DF = M.wczytaj_parametry()
APP = str(Path(__file__).parent.parent / "app.py")
# Odczytane wzrokowo ze strony 100 oryginału (g CO2e/t-km, diesel, średni ładunek).
GLEC_TABLE8 = {"Zestaw 34–40 t": 101, "Zestaw do 34 t": 124, "Sztywna 26–32 t": 125, "Sztywna 20–26 t": 139,
               "Sztywna 12–20 t": 191, "Sztywna 7,5–12 t": 223, "Sztywna 3,5–7,5 t": 335}
ZL = dict(km_drogowe=700, masa_t=20, objetosc_m3=0, termin_dni=None)


def test_klasy_zgodne_z_oryginalem():
    assert set(M.KLASY_POJAZDU) == set(GLEC_TABLE8)
    for klasa, g in GLEC_TABLE8.items():
        assert P[M.KLASY_POJAZDU[klasa]] == pytest.approx(g / 1000)
        wiersz = DF.set_index("klucz").loc[M.KLASY_POJAZDU[klasa]]
        assert "Table 8" in wiersz["zrodlo"] and wiersz["status"].startswith("ZWERYFIKOWANO")


def test_domyslnie_zestaw_34_40():
    w = M.oblicz_warianty(ZL, P, trakcja="elektryczna")
    assert w["Drogowy"]["co2_kg"] == pytest.approx(20 * 700 * 0.101)
    assert M.oblicz_warianty(dict(ZL, klasa_pojazdu=""), P, trakcja="elektryczna") == w
    assert M.oblicz_warianty(dict(ZL, klasa_pojazdu=None), P, trakcja="elektryczna") == w
    assert M.oblicz_warianty(dict(ZL, klasa_pojazdu=float("nan")), P, trakcja="elektryczna") == w


@pytest.mark.parametrize("klasa,g", GLEC_TABLE8.items())
def test_klasa_zmienia_emisje_drogowe_i_dowoz(klasa, g):
    w = M.oblicz_warianty(dict(ZL, klasa_pojazdu=klasa), P, trakcja="elektryczna")
    assert w["Drogowy"]["co2_kg"] == pytest.approx(20 * 700 * g / 1000)
    d = P["dowoz_km"]
    assert w["Intermodalny"]["co2_kg"] == pytest.approx(
        20 * (2 * d * g / 1000 + 700 * P["co2_rail_electric_kontener"]) + 2 * 20 * P["co2_transship"])
    assert w["Kolejowy"]["co2_kg"] == pytest.approx(20 * 700 * P["co2_rail_electric"])  # kolej bez zmian


def test_mniejszy_pojazd_wiecej_co2():
    kolejne = [M.oblicz_warianty(dict(ZL, klasa_pojazdu=k), P, trakcja="elektryczna")["Drogowy"]["co2_kg"] for k in M.KLASY_POJAZDU]
    assert kolejne == sorted(kolejne) and len(set(kolejne)) == len(kolejne)


@pytest.mark.parametrize("zla", ["Rower", "zestaw 34-40 t", 5])
def test_nieznana_klasa_to_blad(zla):
    with pytest.raises(ValueError, match="Nieznana klasa"):
        M.oblicz_warianty(dict(ZL, klasa_pojazdu=zla), P, trakcja="elektryczna")


def test_csv_z_kolumna_klasa_i_bez():
    csv = ("id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,klasa_pojazdu\n"
           "1,A,B,700,20,40,,Sztywna 3,5–7,5 t\n2,A,B,700,20,40,,\n").replace("Sztywna 3,5–7,5 t", '"Sztywna 3,5–7,5 t"')
    wyn = M.przetworz_csv(M.wczytaj_csv(csv.encode("utf-8")), P, {"co2": 1, "koszt": 1, "czas": 1}, trakcja="elektryczna")
    assert wyn["Drogowy_co2_kg"].tolist() == pytest.approx([20 * 700 * 0.335, 20 * 700 * 0.101])


def test_csv_zla_klasa_to_blad_z_numerem_wiersza():
    csv = "id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,klasa_pojazdu\n1,A,B,700,20,40,,Rower\n"
    with pytest.raises(ValueError, match="Wiersz 2: Nieznana klasa"):
        M.przetworz_csv(M.wczytaj_csv(csv.encode("utf-8")), P, {"co2": 1, "koszt": 1, "czas": 1}, trakcja="elektryczna")


def test_raport_pdf_zawiera_klase():
    from pypdf import PdfReader
    zl = dict(ZL, skad="A", dokad="B", klasa_pojazdu="Sztywna 12–20 t")
    w = M.oblicz_warianty(zl, P, trakcja="elektryczna")
    pdf = raport_pdf(zl, w, M.ranking(w, {"co2": 1, "koszt": 1, "czas": 1}), {"co2": 1, "koszt": 1, "czas": 1},
                     "elektryczna", DF, parametry=P)
    tekst = "".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)
    assert "Klasa pojazdu" in tekst and "12" in tekst


def test_selektor_w_aplikacji():
    at = AppTest.from_file(APP, default_timeout=30).run()
    sb = next(s for s in at.selectbox if s.label == "Klasa pojazdu drogowego")
    assert sb.value == M.KLASA_DOMYSLNA
    sb.set_value("Sztywna 3,5–7,5 t").run()
    assert not at.exception
    tab = at.dataframe[0].value
    assert tab.loc["Drogowy", "CO₂e [kg]"] == pytest.approx(20 * 700 * 0.335)
