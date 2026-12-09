"""Odpowiedniki emisji (drzewa, auto, prąd...) z data/odpowiedniki.csv: własności, brzegi, raport i aplikacja."""
import io
import math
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
WAGI = {"co2": 1, "koszt": 1, "czas": 1}
TAB = pd.read_csv(Path(__file__).parent.parent / "trasaco2" / "data" / "odpowiedniki.csv")


def test_plik_kompletny_i_dodatni():
    assert TAB["klucz"].is_unique and len(TAB) >= 6
    for k in ("nazwa", "jednostka", "zrodlo", "status"):
        assert TAB[k].astype(str).str.strip().str.len().gt(0).all()
    assert (TAB["kg_co2_na_jednostke"] > 0).all()
    d = TAB.set_index("klucz")
    assert d.loc["drzewo", "status"].startswith("DO WERYFIKACJI")
    assert d.loc["prad", "kg_co2_na_jednostke"] == pytest.approx(M.KOBIZE_PL_KG_MWH / 1000)


@pytest.mark.parametrize("e", [0, 0.001, 1, 22, 1234.5, 1e7])
def test_wlasnosci_liniowosc_i_brak_nan(e):
    o = M.odpowiedniki(e)
    assert len(o) == len(TAB)
    for x, kg in zip(o, TAB["kg_co2_na_jednostke"]):
        assert math.isfinite(x["ilosc"]) and x["ilosc"] >= 0
        assert x["ilosc"] == pytest.approx(e / kg)
    assert next(x for x in M.odpowiedniki(22) if x["klucz"] == "drzewo")["ilosc"] == pytest.approx(1)


@pytest.mark.parametrize("zle", [None, float("nan"), float("inf"), -1, "abc", ""])
def test_dane_niepoprawne_daja_pusta_liste(zle):
    assert M.odpowiedniki(zle) == []


@pytest.mark.parametrize("x,t", [(0.004, "0,00"), (3.456, "3,46"), (12.34, "12,3"), (123.4, "123"), (12345.6, "12 346")])
def test_format_ilosci(x, t):
    assert M.format_ilosci(x) == t


def test_raport_pdf_zawiera_odpowiedniki():
    from pypdf import PdfReader
    zl = dict(km_drogowe=700, masa_t=20, objetosc_m3=0, termin_dni=None, bocznica=True, skad="A", dokad="B")
    w = M.oblicz_warianty(zl, P)
    pdf = raport_pdf(zl, w, M.ranking(w, WAGI), WAGI, "elektryczna", DF, parametry=P)
    tekst = " ".join(" ".join(p.extract_text().split()) for p in PdfReader(io.BytesIO(pdf)).pages)
    assert "Co to znaczy w praktyce" in tekst and "drzewa rosnące przez rok" in tekst


def test_aplikacja_pokazuje_odpowiedniki():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert any("Co to znaczy w praktyce" in e.label for e in at.expander)
