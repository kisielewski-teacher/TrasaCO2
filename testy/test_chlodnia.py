"""Transport w kontrolowanej temperaturze (GLEC v3.1: +12% do współczynników drogi i kolei, s. 97 i 104)."""
import io
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M
from trasaco2.report import raport_pdf

P, DF = M.wczytaj_parametry()
APP = str(Path(__file__).parent.parent / "app.py")
WAGI = {"co2": 1, "koszt": 1, "czas": 1}
ZL = dict(km_drogowe=700, masa_t=20, objetosc_m3=0, termin_dni=None, bocznica=True)


def test_parametr_zgodny_z_oryginalem():
    assert P["mnoznik_chlodnia"] == pytest.approx(1.12)
    w = DF.set_index("klucz").loc["mnoznik_chlodnia"]
    assert "GLEC Framework v3.1" in w["zrodlo"] and "s. 97" in w["zrodlo"] and "s. 104" in w["zrodlo"]
    assert w["status"].startswith("ZWERYFIKOWANO")


@pytest.mark.parametrize("trakcja", list(M.TRAKCJE))
@pytest.mark.parametrize("klasa", M.KLASY_DOSTEPNE)
@pytest.mark.parametrize("ladunek", M.LADUNKI_KOLEJ)
def test_chlodnia_mnozy_emisje_drogi_i_kolei_ale_nie_przeladunek_kosztu_ani_czasu(ladunek, klasa, trakcja):
    # Lotniczy i wodny: tylko dowóz drogowy dostaje +12% (GLEC dotyczy drogi i kolei), osobno w test_lotniczy_wodny.py
    zwykly = M.oblicz_warianty(dict(ZL, ladunek_kolej=ladunek, klasa_pojazdu=klasa), P, trakcja)
    chlod = M.oblicz_warianty(dict(ZL, ladunek_kolej=ladunek, klasa_pojazdu=klasa, chlodnia="tak"), P, trakcja)
    przel = {"Drogowy": 0, "Kolejowy": 0, "Kolej z dowozem": 1, "Intermodalny": 2}   # liczba przeładunków (nie podlegają podwyżce)
    for n in M.WARIANTY[:4]:
        oczekiwane = (zwykly[n]["co2_kg"] - 20 * przel[n] * P["co2_transship"]) * 1.12 + 20 * przel[n] * P["co2_transship"]
        assert chlod[n]["co2_kg"] == pytest.approx(oczekiwane)
        assert chlod[n]["koszt_pln"] == zwykly[n]["koszt_pln"] and chlod[n]["czas_dni"] == zwykly[n]["czas_dni"]
        assert chlod[n]["co2_kg"] > zwykly[n]["co2_kg"]


@pytest.mark.parametrize("wartosc,oczekiwane", [("tak", True), ("Tak", True), ("1", True), (True, True), ("nie", False), ("", False),
                                                 (None, False), (float("nan"), False), ("cokolwiek", False), (False, False)])
def test_interpretacja_pola_chlodnia(wartosc, oczekiwane):
    w = M.oblicz_warianty(dict(ZL, chlodnia=wartosc), P)
    bazowe = M.oblicz_warianty(ZL, P)["Drogowy"]["co2_kg"]
    assert (w["Drogowy"]["co2_kg"] == pytest.approx(bazowe * 1.12)) is oczekiwane


def test_brak_pola_chlodnia_nie_zmienia_wynikow():
    assert M.oblicz_warianty(ZL, P) == M.oblicz_warianty(dict(ZL, chlodnia=False), P)


def test_csv_z_kolumna_chlodnia():
    csv = ("id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,chlodnia\n"
           "1,A,B,700,20,40,,tak\n2,A,B,700,20,40,,nie\n3,A,B,700,20,40,,\n")
    wyn = M.przetworz_csv(M.wczytaj_csv(csv.encode("utf-8")), P, WAGI)
    d = wyn["Drogowy_co2_kg"].tolist()
    assert d[0] == pytest.approx(d[1] * 1.12) and d[1] == pytest.approx(d[2])


def test_raport_pdf_wspomina_chlodnie():
    from pypdf import PdfReader
    zl = dict(ZL, skad="A", dokad="B")
    def tekst(z):
        w = M.oblicz_warianty(z, P)
        pdf = raport_pdf(z, w, M.ranking(w, WAGI), WAGI, "elektryczna", DF, parametry=P)
        return " ".join(" ".join(p.extract_text().split()) for p in PdfReader(io.BytesIO(pdf)).pages)
    assert "Kontrolowana temperatura nie" in tekst(zl)
    assert "+12% CO₂" in tekst(dict(zl, chlodnia=True))


def test_pole_w_aplikacji():
    at = AppTest.from_file(APP, default_timeout=60).run()
    pole = next(c for c in at.checkbox if c.label.startswith("Transport w kontrolowanej temperaturze"))
    przed = at.dataframe[0].value.loc["Drogowy", "CO₂e [kg]"]
    pole.check().run()
    assert not at.exception
    assert at.dataframe[0].value.loc["Drogowy", "CO₂e [kg]"] == pytest.approx(przed * 1.12)
