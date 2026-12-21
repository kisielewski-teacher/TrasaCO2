"""Opłata e-TOLL (stawki 2026) w koszcie przewozu drogowego: dane, wzór, liczba pojazdów, norma Euro, CSV, aplikacja."""
import math
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M

P, DF = M.wczytaj_parametry()
D = DF.set_index("klucz")
APP = str(Path(__file__).parent.parent / "app.py")
ZL = dict(km_drogowe=700, masa_t=20, objetosc_m3=0, termin_dni=None)
# Stawki 2026 [zł/km] odczytane z gov.pl: (masa, euro) -> (A i S, GP i G)
TABELA = {("do12", "e2"): (0.60, 0.49), ("do12", "e3"): (0.52, 0.43), ("do12", "e4"): (0.43, 0.35), ("do12", "e5"): (0.31, 0.25),
          ("od12", "e2"): (0.80, 0.62), ("od12", "e3"): (0.69, 0.56), ("od12", "e4"): (0.56, 0.45), ("od12", "e5"): (0.42, 0.32)}


@pytest.mark.parametrize("klucz,wart", TABELA.items())
def test_stawki_zgodne_z_tabela_2026(klucz, wart):
    m, e = klucz
    assert P[f"etoll_{m}_{e}_as"] == wart[0] and P[f"etoll_{m}_{e}_gpg"] == wart[1]
    assert D.loc[f"etoll_{m}_{e}_as", "status"].startswith("DO WERYFIKACJI") and "1244" in D.loc[f"etoll_{m}_{e}_as", "zrodlo"]


def test_stawki_monotoniczne_czystszy_taniej_i_gpg_taniej_niz_as():
    for m in ("do12", "od12"):
        for k in ("as", "gpg"):
            s = [P[f"etoll_{m}_{e}_{k}"] for e in ("e2", "e3", "e4", "e5")]
            assert s == sorted(s, reverse=True) and len(set(s)) == 4
        assert all(P[f"etoll_{m}_{e}_gpg"] < P[f"etoll_{m}_{e}_as"] for e in ("e2", "e3", "e4", "e5"))
    assert all(P[f"etoll_od12_{e}_{k}"] > P[f"etoll_do12_{e}_{k}"] for e in ("e2", "e3", "e4", "e5") for k in ("as", "gpg"))


def test_oplata_w_koszcie_drogowym_domyslnie():
    km = 700
    opl = P["udzial_drog_as"] * 0.42 + P["udzial_drog_gpg"] * 0.32
    w = M.oblicz_warianty(ZL, P)["Drogowy"]["koszt_pln"]
    assert w == pytest.approx(20 * km * P["koszt_road"] + km * opl)


@pytest.mark.parametrize("euro,as_,gpg", [("max EURO 2", 0.80, 0.62), ("EURO 3", 0.69, 0.56), ("EURO 4", 0.56, 0.45), (M.EURO_DOMYSLNE, 0.42, 0.32)])
def test_norma_euro_zmienia_tylko_koszt(euro, as_, gpg):
    base = M.oblicz_warianty(ZL, P)["Drogowy"]
    w = M.oblicz_warianty(dict(ZL, norma_euro=euro), P)["Drogowy"]
    assert w["koszt_pln"] == pytest.approx(20 * 700 * P["koszt_road"] + 700 * (P["udzial_drog_as"] * as_ + P["udzial_drog_gpg"] * gpg))
    assert w["co2_kg"] == base["co2_kg"] and w["czas_dni"] == base["czas_dni"]


def test_domyslna_norma_gdy_puste_i_blad_dla_nieznanej():
    w = M.oblicz_warianty(ZL, P)
    for puste in ("", None, float("nan")):
        assert M.oblicz_warianty(dict(ZL, norma_euro=puste), P) == w
    for zla in ("EURO 6", "euro 3", 5):
        with pytest.raises(ValueError, match="Nieznany rodzaj normy Euro"):
            M.oblicz_warianty(dict(ZL, norma_euro=zla), P)


@pytest.mark.parametrize("masa,pojazdy", [(0.1, 1), (24, 1), (24.01, 2), (48, 2), (49, 3), (100, 5)])
def test_liczba_pojazdow_z_masy(masa, pojazdy):
    assert M.liczba_pojazdow(dict(masa_t=masa), masa) == pojazdy   # klasa domyślna: ładowność 24 t


def test_oplata_rosnie_skokowo_z_liczba_pojazdow_a_nie_z_masa_ciagle():
    ZZ = dict(ZL, masa_t=24)
    A = M.oblicz_warianty(ZZ, P)["Drogowy"]["koszt_pln"]
    B = M.oblicz_warianty(dict(ZZ, masa_t=25), P)["Drogowy"]["koszt_pln"]
    opl = P["udzial_drog_as"] * 0.42 + P["udzial_drog_gpg"] * 0.32
    assert B - A == pytest.approx(1 * 700 * P["koszt_road"] + 700 * opl)   # drugi pojazd


def test_klasa_do_12_t_ma_nizsza_stawke_i_dowoz_tez_ja_placi():
    zl = dict(ZL, masa_t=2, klasa_pojazdu="Sztywna 3,5–7,5 t")
    opl_do12 = P["udzial_drog_as"] * 0.31 + P["udzial_drog_gpg"] * 0.25
    assert M.oplata_za_km(zl, P) == pytest.approx(opl_do12)
    d, m = P["dowoz_km"], P["mnoznik_koszt_rigid_3_7"]
    w = M.oblicz_warianty(zl, P)
    assert w["Drogowy"]["koszt_pln"] == pytest.approx(2 * 700 * P["koszt_road"] * m + 700 * opl_do12)
    assert w["Intermodalny"]["koszt_pln"] == pytest.approx(2 * (2 * d * P["koszt_road"] * m + 700 * P["koszt_rail"]) + 2 * 2 * P["koszt_transship"] + 2 * d * opl_do12)
    assert w["Kolejowy"]["koszt_pln"] == pytest.approx(2 * 700 * P["koszt_rail"])   # kolej bez opłaty drogowej


def test_wlasnosci_koszt_skonczony_dla_wszystkich_klas_euro_i_mas():
    for k in M.KLASY_DOSTEPNE:
        for e in M.EURO:
            for masa in (0.1, 5, 24, 500):
                for n, v in M.oblicz_warianty(dict(ZL, masa_t=masa, klasa_pojazdu=k, norma_euro=e, lotnisko="tak", droga_wodna="tak", port_morski="tak"), P).items():
                    assert math.isfinite(v["koszt_pln"]) and v["koszt_pln"] > 0, (n, k, e, masa)


def test_csv_norma_euro():
    csv = "id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,norma_euro\n1,A,B,700,20,40,,max EURO 2\n2,A,B,700,20,40,,\n"
    wyn = M.przetworz_csv(M.wczytaj_csv(csv.encode("utf-8")), P, {"co2": 1, "koszt": 1, "czas": 1})
    assert wyn["Drogowy_koszt_pln"].iloc[0] > wyn["Drogowy_koszt_pln"].iloc[1]
    with pytest.raises(ValueError, match="Wiersz 2: Nieznany rodzaj normy Euro"):
        M.przetworz_csv(M.wczytaj_csv(csv.replace("max EURO 2", "EURO 9").encode("utf-8")), P, {"co2": 1, "koszt": 1, "czas": 1})


def test_selektor_euro_w_aplikacji():
    at = AppTest.from_file(APP, default_timeout=30).run()
    sb = next(s for s in at.selectbox if s.label == "Norma Euro pojazdu")
    assert sb.value == M.EURO_DOMYSLNE
    k1 = at.dataframe[0].value.loc["Drogowy", "Koszt [PLN]"]
    sb.set_value("max EURO 2").run()
    assert not at.exception
    assert at.dataframe[0].value.loc["Drogowy", "Koszt [PLN]"] > k1
