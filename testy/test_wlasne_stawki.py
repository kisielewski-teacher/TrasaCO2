"""Czas kolei (oczekiwanie na pociąg) oraz własne stawki i czasy z ofert przewoźników (nadpisywanie parametrów)."""
import math
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M
from trasaco2.report import raport_pdf

P, DF = M.wczytaj_parametry()
APP = str(Path(__file__).parent.parent / "app.py")
ZL = dict(km_drogowe=700, masa_t=20, objetosc_m3=0, termin_dni=None, bocznica_nadawca=True, bocznica_odbiorca=True)
WAGI = {"co2": 1, "koszt": 1, "czas": 1}


def test_oczekiwanie_na_pociag_dolicza_sie_do_wszystkich_wariantow_kolejowych_raz():
    w = M.oblicz_warianty(ZL, P)
    d = P["dowoz_km"]
    assert w["Kolejowy"]["czas_dni"] * 24 == pytest.approx(700 / P["predkosc_rail"] + P["oczekiwanie_pociag_h"])
    assert w["Intermodalny"]["czas_dni"] * 24 == pytest.approx(2 * d / P["predkosc_road"] + 700 / P["predkosc_rail"] + 2 * P["czas_transship"] + P["oczekiwanie_pociag_h"])
    P0 = dict(P, oczekiwanie_pociag_h=0.0)
    w0 = M.oblicz_warianty(ZL, P0)
    for n in ("Kolejowy", "Kolej z dowozem", "Intermodalny"):
        assert (w[n]["czas_dni"] - w0[n]["czas_dni"]) * 24 == pytest.approx(P["oczekiwanie_pociag_h"])
    for n in ("Drogowy", "Lotniczy", "Morski", "Wodny śródlądowy"):
        assert w[n]["czas_dni"] == w0[n]["czas_dni"]


def test_nadpisanie_zmienia_wynik_status_i_nie_psuje_oryginalu():
    P2, DF2 = M.z_nadpisaniami(P, DF, {"koszt_rail": 0.5, "predkosc_rail": 40.0, "koszt_road": P["koszt_road"]})
    assert P2["koszt_rail"] == 0.5 and P2["predkosc_rail"] == 40.0 and P["koszt_rail"] != 0.5       # oryginał bez zmian
    w, w2 = M.oblicz_warianty(ZL, P), M.oblicz_warianty(ZL, P2)
    assert w2["Kolejowy"]["koszt_pln"] == pytest.approx(20 * 700 * 0.5 + 2 * 20 * P["koszt_bocznica"])
    assert w2["Kolejowy"]["czas_dni"] < w["Kolejowy"]["czas_dni"]
    D2 = DF2.set_index("klucz")
    assert D2.loc["koszt_rail", "status"].startswith("UŻYTKOWNIK") and D2.loc["koszt_rail", "wartosc"] == 0.5
    assert D2.loc["koszt_road", "status"] == DF.set_index("klucz").loc["koszt_road", "status"]   # wartość równa domyślnej: bez zmiany
    assert DF.set_index("klucz").loc["koszt_rail", "status"].startswith("PRZYKŁAD")             # tabela źródeł nie zmutowana


def test_puste_nadpisania_to_te_same_parametry():
    assert M.z_nadpisaniami(P, DF, {})[0] == P and M.z_nadpisaniami(P, DF, None)[0] == P


@pytest.mark.parametrize("klucz,wartosc,komunikat", [("koszt_rail", -1, "nieprawidłowa"), ("predkosc_rail", 0, "nieprawidłowa"),
                                                      ("koszt_road", float("nan"), "nieprawidłowa"), ("koszt_road", float("inf"), "nieprawidłowa"),
                                                      ("koszt_rail", "abc", "nie jest liczbą"), ("co2_road", 0.1, "Nie można zmienić")])
def test_nieprawidlowe_nadpisania_to_blad(klucz, wartosc, komunikat):
    with pytest.raises(ValueError, match=komunikat):
        M.z_nadpisaniami(P, DF, {klucz: wartosc})


def test_wszystkie_nadpisywalne_istnieja_i_maja_status_przyklad_lub_podobny():
    D = DF.set_index("klucz")
    for k in M.NADPISYWALNE:
        assert k in D.index and P[k] >= M.NADPISYWALNE[k][2]
        assert D.loc[k, "status"].startswith(("PRZYKŁAD", "SZACUNEK"))


def test_wlasnosci_wynik_skonczony_dla_skrajnych_stawek():
    for k, (_, _, minimum) in M.NADPISYWALNE.items():
        for v in (minimum, minimum + 1e-6, 1e4):
            P2, _ = M.z_nadpisaniami(P, DF, {k: v})
            for n, x in M.oblicz_warianty(dict(ZL, lotnisko="tak", droga_wodna="tak", port_morski="tak"), P2).items():
                assert all(math.isfinite(x[f]) and x[f] >= 0 for f in ("co2_kg", "koszt_pln", "czas_dni")), (k, v, n)


def test_raport_pdf_pokazuje_status_uzytkownika():
    from io import BytesIO
    from pypdf import PdfReader
    P2, DF2 = M.z_nadpisaniami(P, DF, {"koszt_rail": 0.5})
    w = M.oblicz_warianty(dict(ZL, skad="A", dokad="B"), P2)
    pdf = raport_pdf(dict(ZL, skad="A", dokad="B"), w, M.ranking(w, WAGI), WAGI, "elektryczna", DF2, parametry=P2)
    assert "UŻYTKOWNIK" in "".join(p.extract_text() for p in PdfReader(BytesIO(pdf)).pages)


def test_aplikacja_wlasna_stawka_zmienia_wynik_i_tabele_zrodel():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    k0 = at.dataframe[0].value.loc["Intermodalny", "Koszt [PLN]"]
    pole = next(x for x in at.number_input if x.label.startswith("Koszt przewozu kolejowego"))
    assert pole.value == P["koszt_rail"]
    pole.set_value(0.60).run()
    assert not at.exception
    assert at.dataframe[0].value.loc["Intermodalny", "Koszt [PLN]"] > k0
    zrodla = next(d.value for d in at.dataframe if "status" in d.value.columns)
    assert zrodla.set_index("klucz").loc["koszt_rail", "status"].startswith("UŻYTKOWNIK")
