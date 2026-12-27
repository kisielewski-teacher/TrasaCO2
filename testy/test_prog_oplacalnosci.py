"""Próg opłacalności kolei liczony z modelu: zgodność z bezpośrednim przeliczeniem, własności, ostrzeżenie, aplikacja."""
import math
import sys
import time
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M

P, DF = M.wczytaj_parametry()
APP = str(Path(__file__).parent.parent / "app.py")
ZL = dict(km_drogowe=700, masa_t=20, objetosc_m3=40, termin_dni=None, bocznica_nadawca=False, bocznica_odbiorca=False)


def wyn(z, km, trakcja="elektryczna", ratio=1.0, p=P):
    return M.oblicz_warianty(dict(z, km_drogowe=km, km_kolejowe=km * ratio), p, trakcja)


@pytest.mark.parametrize("wariant", M.WARIANTY_KOLEJOWE)
@pytest.mark.parametrize("pole,klucz", [("koszt_pln", "koszt"), ("co2_kg", "co2")])
def test_prog_zgodny_z_bezposrednim_przeliczeniem(wariant, pole, klucz):
    pr = M.progi_oplacalnosci(ZL, P, trakcja="elektryczna")[wariant][klucz]
    assert pr is not None
    if pr == 0.0:
        assert wyn(ZL, 1.0)[wariant][pole] <= wyn(ZL, 1.0)["Drogowy"][pole] + 1e-9
        return
    for km, lepszy in ((pr - 5, False), (pr + 5, True)):
        w = wyn(ZL, km)
        assert (w[wariant][pole] <= w["Drogowy"][pole]) == lepszy, (wariant, km, pr)


def test_domyslne_progi_sensowne_i_ulozone():
    pr = M.progi_oplacalnosci(ZL, P, trakcja="elektryczna")
    assert pr["Kolejowy"]["co2"] == 0.0                                                 # emisyjnie kolej bez dowozu wygrywa od razu
    assert 0 < pr["Kolejowy"]["koszt"] < pr["Kolej z dowozem"]["koszt"]                 # kosztowo dopiero po opłaceniu bocznic
    assert 0 < pr["Kolej z dowozem"]["koszt"] < pr["Intermodalny"]["koszt"]             # jeden dowóz < dwa dowozy
    assert pr["Intermodalny"]["co2"] < pr["Intermodalny"]["koszt"]                      # emisyjnie kolej wygrywa wcześniej niż kosztowo
    assert all(v["czas"] is None for v in pr.values())                                  # kolej wolniejsza przy domyślnych czasach


def test_wyzsza_stawka_kolei_przesuwa_prog_i_moze_go_usunac():
    P2 = dict(P, koszt_rail=0.2)
    assert M.progi_oplacalnosci(ZL, P2, trakcja="elektryczna")["Intermodalny"]["koszt"] > M.progi_oplacalnosci(ZL, P, trakcja="elektryczna")["Intermodalny"]["koszt"]
    P3 = dict(P, koszt_rail=0.5)   # droższa niż droga: nigdy nie wygra kosztowo
    assert M.progi_oplacalnosci(ZL, P3, trakcja="elektryczna")["Intermodalny"]["koszt"] is None


def test_prog_czasu_gdy_kolej_szybsza():
    P2 = dict(P, predkosc_rail=200.0, oczekiwanie_pociag_h=0.0, czas_transship=0.0)   # nierealnie szybka kolej
    c = M.progi_oplacalnosci(ZL, P2, trakcja="elektryczna")["Intermodalny"]["czas"]
    assert c is not None and 0 < c <= M.MAKS_KM_PROGU
    w = wyn(ZL, c, p=P2)
    assert w["Intermodalny"]["czas_dni"] <= w["Drogowy"]["czas_dni"]


def test_proporcja_km_kolejowych_jest_zachowana():
    gesta = M.progi_oplacalnosci(dict(ZL, km_kolejowe=1000), P, trakcja="elektryczna")["Intermodalny"]["koszt"]    # tor 1,43 x droga
    prosta = M.progi_oplacalnosci(ZL, P, trakcja="elektryczna")["Intermodalny"]["koszt"]
    assert gesta > prosta


@pytest.mark.parametrize("trakcja", list(M.TRAKCJE))
@pytest.mark.parametrize("klasa", [M.KLASA_AUTO, "Sztywna 3,5–7,5 t", M.KLASA_DOMYSLNA])
@pytest.mark.parametrize("masa", [0.5, 24, 100])
def test_wlasnosci_prog_w_zakresie_i_skonczony(trakcja, klasa, masa):
    pr = M.progi_oplacalnosci(dict(ZL, masa_t=masa, klasa_pojazdu=klasa), P, trakcja)
    for n, v in pr.items():
        for k, x in v.items():
            assert x is None or (math.isfinite(x) and 0.0 <= x <= M.MAKS_KM_PROGU), (n, k, x)


def test_ostrzezenie_liczone_szybko_dla_wielu_wierszy():
    t = time.time()
    for km in range(50, 1500, 7):
        M.ostrzezenia(dict(ZL, km_drogowe=km), P, trakcja="elektryczna")
    assert time.time() - t < 3.0   # ok. 200 wierszy, bez skanu czasu


def test_ostrzezenie_nigdy_tansza_kolej():
    o = M.ostrzezenia(ZL, dict(P, koszt_rail=0.5), trakcja="elektryczna")
    assert len(o) == 1 and "żaden dostępny wariant kolejowy nie jest tańszy" in o[0]


def test_dostepny_najtanszy_wariant_w_ostrzezeniu_zalezy_od_bocznic():
    z = dict(ZL, km_drogowe=200)
    assert "„Intermodalny”" in M.ostrzezenia(z, P, trakcja="elektryczna")[0]
    assert M.ostrzezenia(dict(z, bocznica_nadawca=True, bocznica_odbiorca=True, km_drogowe=400), P, trakcja="elektryczna") == []     # powyżej progu kolei bez dowozu


def test_csv_ostrzezenie_z_progiem():
    csv = "id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni\n1,A,B,300,20,40,\n2,A,B,2000,20,40,\n"
    wyn_ = M.przetworz_csv(M.wczytaj_csv(csv.encode("utf-8")), P, {"co2": 1, "koszt": 1, "czas": 1}, trakcja="elektryczna")
    assert "próg opłacalności" in wyn_.loc[0, "ostrzezenie"] and not wyn_.loc[1, "ostrzezenie"]


def test_sekcja_progu_w_aplikacji():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    ex = next(e for e in at.expander if e.label.startswith("Próg opłacalności kolei"))
    tekst = " ".join(m.value for m in ex.markdown)
    assert "Intermodalny" in tekst and "od ok." in tekst and "na każdej trasie" in tekst
