"""Czas przewozu drogowego z przerwami i odpoczynkiem kierowcy (rozp. 561/2006) oraz koszt per klasa pojazdu."""
import math
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M

P, DF = M.wczytaj_parametry()
OPL = P["udzial_drog_as"] * P["etoll_2027_od12_e5_as"] + P["udzial_drog_gpg"] * P["etoll_2027_od12_e5_gpg"]   # e-TOLL za km, 1 pojazd, zestaw, EURO 5+
APP = str(Path(__file__).parent.parent / "app.py")
V = P["predkosc_jazdy_road"]
ZL = dict(km_drogowe=700, masa_t=20, objetosc_m3=0, termin_dni=None)


@pytest.mark.parametrize("jazda_h,oczek_h", [
    (4.0, 4.0),                 # bez przerwy
    (4.5, 4.5),                 # dokładnie 4,5 h: przerwa jeszcze niepotrzebna
    (5.0, 5.0 + 0.75),          # jedna przerwa
    (9.0, 9.0 + 0.75),          # pełny dzień: jedna przerwa
    (10.0, 10.0 + 0.75 + 11),   # drugi dzień ma tylko 1 h jazdy, więc bez przerwy
    (18.0, 18.0 + 2 * 0.75 + 11),
    (19.0, 19.0 + 2 * 0.75 + 22),   # trzeci dzień: 1 h jazdy
])
def test_jeden_kierowca_przerwy_i_odpoczynek(jazda_h, oczek_h):
    assert M.czas_drogowy_h(jazda_h * V, 1, P) == pytest.approx(oczek_h)


@pytest.mark.parametrize("jazda_h,oczek_h", [(10.0, 10.0), (18.0, 18.0), (18.5, 18.5 + 9), (37.0, 37.0 + 18)])
def test_zaloga_dwuosobowa(jazda_h, oczek_h):
    assert M.czas_drogowy_h(jazda_h * V, 2, P) == pytest.approx(oczek_h)


def test_wlasnosci_monotonicznosc_i_zaloga_szybsza():
    kolejne = [M.czas_drogowy_h(km, 1, P) for km in range(1, 5000, 7)]
    assert all(b >= a - 1e-9 for a, b in zip(kolejne, kolejne[1:]))
    for km in (1, 100, 316, 630, 700, 2000, 9999, 20000):
        t1, t2 = M.czas_drogowy_h(km, 1, P), M.czas_drogowy_h(km, 2, P)
        assert math.isfinite(t1) and t1 >= km / V and t2 >= km / V and t2 <= t1 + 1e-9


def test_wariant_drogowy_uzywa_modelu_czasu():
    w = M.oblicz_warianty(ZL, P)
    assert w["Drogowy"]["czas_dni"] * 24 == pytest.approx(M.czas_drogowy_h(700, 1, P))
    w2 = M.oblicz_warianty(dict(ZL, kierowcy=2), P)
    assert w2["Drogowy"]["czas_dni"] < w["Drogowy"]["czas_dni"]
    assert w2["Drogowy"]["co2_kg"] == w["Drogowy"]["co2_kg"] and w2["Drogowy"]["koszt_pln"] == w["Drogowy"]["koszt_pln"]


def test_termin_krotszy_niz_przerwy_odrzuca_droge():
    # 700 km: 10 h jazdy + przerwa + 11 h odpoczynku = 21,75 h, czyli ponad 0,8 doby (19,2 h)
    assert M.oblicz_warianty(dict(ZL, termin_dni=0.8), P)["Drogowy"]["na_czas"] is False
    assert M.oblicz_warianty(dict(ZL, termin_dni=0.8, kierowcy=2), P)["Drogowy"]["na_czas"] is True


@pytest.mark.parametrize("v,n", [(None, 1), ("", 1), (float("nan"), 1), (1, 1), ("2", 2), (2.0, 2)])
def test_liczba_kierowcow(v, n):
    assert M.liczba_kierowcow(dict(kierowcy=v)) == n


@pytest.mark.parametrize("zle", [3, 0, "dwóch", -1])
def test_zla_liczba_kierowcow(zle):
    with pytest.raises(ValueError, match="Nieznana liczba kierowców"):
        M.oblicz_warianty(dict(ZL, kierowcy=zle), P)


def test_koszt_zalezy_od_klasy_i_zestaw_ma_mnoznik_1():
    base = M.oblicz_warianty(ZL, P)["Drogowy"]["koszt_pln"]
    assert base == pytest.approx(20 * 700 * P["koszt_road"] + 700 * OPL)
    koszty = [M.oblicz_warianty(dict(ZL, klasa_pojazdu=k, norma_euro="EURO 5 lub nowsza (w tym VI)"), P)["Drogowy"]["koszt_pln"] - 0 for k in M.KLASY_POJAZDU]
    assert koszty == sorted(koszty) and len(set(koszty)) == len(koszty)   # mniejsza klasa = drożej
    assert set(M.MNOZNIK_KOSZTU) | {M.KLASA_DOMYSLNA} == set(M.KLASY_POJAZDU)
    for k, klucz in M.MNOZNIK_KOSZTU.items():
        assert P[klucz] >= 1 and DF.set_index("klucz").loc[klucz, "status"].startswith("PRZYKLAD")


def test_koszt_klasy_obejmuje_dowoz():
    d = P["dowoz_km"]
    zl = dict(ZL, klasa_pojazdu="Sztywna 3,5–7,5 t")
    w = M.oblicz_warianty(zl, P)["Intermodalny"]["koszt_pln"]
    m = P["mnoznik_koszt_rigid_3_7"]
    toll = P["udzial_drog_as"] * P["etoll_2027_do12_e5_as"] + P["udzial_drog_gpg"] * P["etoll_2027_do12_e5_gpg"]
    pojazdy = M.liczba_pojazdow(zl, 20)
    assert w == pytest.approx(20 * (2 * d * P["koszt_road"] * m + 700 * P["koszt_rail"]) + 2 * 20 * P["koszt_transship"] + 2 * d * toll * pojazdy)


def test_przepisy_zweryfikowane():
    D = DF.set_index("klucz")
    for k, v in dict(jazda_do_przerwy_h=4.5, przerwa_kierowcy_h=0.75, jazda_dzien_h=9.0, odpoczynek_dzienny_h=11.0).items():
        assert P[k] == v and D.loc[k, "status"].startswith("ZWERYFIKOWANO") and "561/2006" in D.loc[k, "zrodlo"]


def test_csv_kierowcy():
    csv = "id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,kierowcy\n1,A,B,700,20,40,,2\n2,A,B,700,20,40,,\n"
    wyn = M.przetworz_csv(M.wczytaj_csv(csv.encode("utf-8")), P, {"co2": 1, "koszt": 1, "czas": 1})
    assert wyn["Drogowy_czas_dni"].iloc[0] < wyn["Drogowy_czas_dni"].iloc[1]
    with pytest.raises(ValueError, match="Wiersz 2: Nieznana liczba kierowców"):
        M.przetworz_csv(M.wczytaj_csv(csv.replace(",2\n", ",5\n", 1).encode("utf-8")), P, {"co2": 1, "koszt": 1, "czas": 1})


def test_selektor_kierowcy_w_aplikacji():
    at = AppTest.from_file(APP, default_timeout=30).run()
    sb = next(s for s in at.selectbox if s.label == "Kierowcy")
    assert sb.value == 1
    t1 = at.dataframe[0].value.loc["Drogowy", "Czas [dni]"]
    sb.set_value(2).run()
    assert not at.exception
    assert at.dataframe[0].value.loc["Drogowy", "Czas [dni]"] < t1
