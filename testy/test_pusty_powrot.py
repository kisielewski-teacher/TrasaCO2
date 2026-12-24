"""Pusty powrót pojazdu w koszcie: domyślnie w stawce przewoźnika, opcjonalnie doliczony (koszt_pusty_km + e-TOLL), CO2 i czas bez zmian."""
import math
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M

P, DF = M.wczytaj_parametry()
APP = str(Path(__file__).parent.parent / "app.py")
ZL = dict(km_drogowe=700, masa_t=20, objetosc_m3=0, termin_dni=None, lotnisko="tak", droga_wodna="tak", port_morski="tak")
PUSTY = dict(powrot_pojazdu=M.POWROT_PUSTY)
TOLL = P["udzial_drog_as"] * P["etoll_2027_od12_e5_as"] + P["udzial_drog_gpg"] * P["etoll_2027_od12_e5_gpg"]
EMPTY_KM = P["koszt_pusty_km"] + TOLL   # na pojazd (20 t = 1 pojazd)


def test_domyslnie_wliczony_i_puste_pola():
    w = M.oblicz_warianty(ZL, P)
    for v in ("", None, float("nan"), M.POWROT_WLICZONY):
        assert M.oblicz_warianty(dict(ZL, powrot_pojazdu=v), P) == w


def test_pusty_powrot_dolicza_km_powrotu_na_odcinkach_drogowych():
    d = P["dowoz_km"]
    a, b = M.oblicz_warianty(ZL, P), M.oblicz_warianty(dict(ZL, **PUSTY), P)
    odcinek = {"Drogowy": 700, "Kolej z dowozem": d, "Intermodalny": 2 * d, "Lotniczy": 2 * d, "Wodny śródlądowy": 2 * d, "Morski": 2 * d}
    for n, km in odcinek.items():
        assert b[n]["koszt_pln"] - a[n]["koszt_pln"] == pytest.approx(km * EMPTY_KM), n
    assert b["Kolejowy"]["koszt_pln"] == a["Kolejowy"]["koszt_pln"]        # kolej bez odcinka drogowego
    for n in a:
        assert b[n]["co2_kg"] == a[n]["co2_kg"] and b[n]["czas_dni"] == a[n]["czas_dni"]


def test_pusty_powrot_skaluje_sie_z_liczba_pojazdow():
    a = M.oblicz_warianty(dict(ZL, masa_t=50), P)["Drogowy"]["koszt_pln"]   # 3 pojazdy
    b = M.oblicz_warianty(dict(ZL, masa_t=50, **PUSTY), P)["Drogowy"]["koszt_pln"]
    assert b - a == pytest.approx(700 * 3 * EMPTY_KM)


def test_pusty_powrot_dla_klasy_do_12_t_ma_nizsza_oplate():
    zl = dict(ZL, masa_t=2, klasa_pojazdu="Sztywna 3,5–7,5 t")
    toll12 = P["udzial_drog_as"] * P["etoll_2027_do12_e5_as"] + P["udzial_drog_gpg"] * P["etoll_2027_do12_e5_gpg"]
    d = M.oblicz_warianty(dict(zl, **PUSTY), P)["Drogowy"]["koszt_pln"] - M.oblicz_warianty(zl, P)["Drogowy"]["koszt_pln"]
    assert d == pytest.approx(700 * (P["koszt_pusty_km"] + toll12))


def test_wlasnosci_koszt_rosnie_skonczony_i_dowolna_klasa():
    for k in M.KLASY_DOSTEPNE:
        for e in M.EURO:
            for masa in (0.1, 24, 500):
                zl = dict(ZL, masa_t=masa, klasa_pojazdu=k, norma_euro=e)
                a, b = M.oblicz_warianty(zl, P), M.oblicz_warianty(dict(zl, **PUSTY), P)
                for n in a:
                    assert math.isfinite(b[n]["koszt_pln"]) and b[n]["koszt_pln"] >= a[n]["koszt_pln"]


@pytest.mark.parametrize("zle", ["Tak", "pusty", 3])
def test_nieznany_sposob_powrotu(zle):
    with pytest.raises(ValueError, match="Nieznany sposób rozliczenia powrotu pojazdu"):
        M.oblicz_warianty(dict(ZL, powrot_pojazdu=zle), P)


def test_parametr_ma_status_przyklad():
    assert DF.set_index("klucz").loc["koszt_pusty_km", "status"].startswith("PRZYKŁAD")


def test_csv_powrot_pojazdu():
    csv = "id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,powrot_pojazdu\n1,A,B,700,20,40,,Pusty powrót doliczony\n2,A,B,700,20,40,,\n"
    wyn = M.przetworz_csv(M.wczytaj_csv(csv.encode("utf-8")), P, {"co2": 1, "koszt": 1, "czas": 1})
    assert wyn["Drogowy_koszt_pln"].iloc[0] > wyn["Drogowy_koszt_pln"].iloc[1]
    assert wyn["Drogowy_co2_kg"].iloc[0] == wyn["Drogowy_co2_kg"].iloc[1]
    with pytest.raises(ValueError, match="Wiersz 2: Nieznany sposób"):
        M.przetworz_csv(M.wczytaj_csv(csv.replace("Pusty powrót doliczony", "Nie wiem").encode("utf-8")), P, {"co2": 1, "koszt": 1, "czas": 1})


def test_selektor_w_aplikacji():
    at = AppTest.from_file(APP, default_timeout=30).run()
    sb = next(s for s in at.selectbox if s.label == "Powrót pojazdu")
    assert sb.value == M.POWROT_WLICZONY
    k1 = at.dataframe[0].value.loc["Drogowy", "Koszt [PLN]"]
    sb.set_value(M.POWROT_PUSTY).run()
    assert not at.exception
    assert at.dataframe[0].value.loc["Drogowy", "Koszt [PLN]"] == pytest.approx(k1 + 700 * EMPTY_KM)
