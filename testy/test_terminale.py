"""Dowóz do terminala osobno dla nadawcy i odbiorcy oraz odległości przy podanych terminalach (routing z podstawionymi odpowiedziami)."""
import math
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M
from trasaco2 import routing as R

P, DF = M.wczytaj_parametry()
APP = str(Path(__file__).parent.parent / "app.py")
D0 = P["dowoz_km"]
ZL = dict(km_drogowe=700, masa_t=20, objetosc_m3=0, termin_dni=None, lotnisko="tak", droga_wodna="tak", port_morski="tak")
ROAD = P["co2_road"]


def test_domyslnie_dowoz_jak_dawniej_i_puste_pola():
    assert M.dowozy(ZL, P) == (D0, D0)
    for v in ("", None, float("nan")):
        assert M.dowozy(dict(ZL, dowoz_nadawca_km=v, dowoz_odbiorca_km=v), P) == (D0, D0)
        assert M.oblicz_warianty(dict(ZL, dowoz_nadawca_km=v), P, trakcja="elektryczna") == M.oblicz_warianty(ZL, P, trakcja="elektryczna")
    assert M.oblicz_warianty(dict(ZL, dowoz_nadawca_km=D0, dowoz_odbiorca_km=D0), P, trakcja="elektryczna") == M.oblicz_warianty(ZL, P, trakcja="elektryczna")


def test_intermodalny_uzywa_obu_dowozow():
    d1, d2 = 12.0, 80.0
    w = M.oblicz_warianty(dict(ZL, dowoz_nadawca_km=d1, dowoz_odbiorca_km=d2), P, trakcja="elektryczna")["Intermodalny"]
    assert w["co2_kg"] == pytest.approx(20 * ((d1 + d2) * ROAD + 700 * P["co2_rail_electric_kontener"]) + 2 * 20 * P["co2_transship"])
    assert w["czas_dni"] * 24 == pytest.approx((d1 + d2) / P["predkosc_road"] + 700 / P["predkosc_rail"] + 2 * P["czas_transship"] + P["oczekiwanie_pociag_h"])


def test_dowoz_zero_to_terminal_na_miejscu_a_nie_domyslny():
    w0 = M.oblicz_warianty(dict(ZL, dowoz_nadawca_km=0, dowoz_odbiorca_km=0), P, trakcja="elektryczna")["Intermodalny"]
    assert w0["co2_kg"] == pytest.approx(20 * 700 * P["co2_rail_electric_kontener"] + 2 * 20 * P["co2_transship"])


@pytest.mark.parametrize("nadawca,odbiorca,oczekiwany", [(True, False, "odbiorca"), (False, True, "nadawca")])
def test_kolej_z_dowozem_liczy_dowoz_po_stronie_bez_bocznicy(nadawca, odbiorca, oczekiwany):
    d1, d2 = 10.0, 90.0
    zl = dict(ZL, dowoz_nadawca_km=d1, dowoz_odbiorca_km=d2, bocznica_nadawca=nadawca, bocznica_odbiorca=odbiorca)
    w = M.oblicz_warianty(zl, P, trakcja="elektryczna")["Kolej z dowozem"]
    d = d2 if oczekiwany == "odbiorca" else d1
    assert w["co2_kg"] == pytest.approx(20 * (d * ROAD + 700 * P["co2_rail_electric"]) + 20 * P["co2_transship"])


@pytest.mark.parametrize("n", ["Lotniczy", "Morski", "Wodny śródlądowy"])
def test_inne_warianty_uzywaja_sumy_dowozow(n):
    a = M.oblicz_warianty(dict(ZL, dowoz_nadawca_km=30, dowoz_odbiorca_km=70), P, trakcja="elektryczna")[n]["co2_kg"]
    b = M.oblicz_warianty(dict(ZL, dowoz_nadawca_km=50, dowoz_odbiorca_km=50), P, trakcja="elektryczna")[n]["co2_kg"]
    assert a == pytest.approx(b)   # ta sama suma = ten sam wynik
    assert M.oblicz_warianty(dict(ZL, dowoz_nadawca_km=0, dowoz_odbiorca_km=0), P, trakcja="elektryczna")[n]["co2_kg"] < b


@pytest.mark.parametrize("zle", [-1, "abc", float("inf")])
def test_zly_dowoz_to_blad(zle):
    with pytest.raises(ValueError, match="Nieprawidłowy dowóz"):
        M.oblicz_warianty(dict(ZL, dowoz_nadawca_km=zle), P, trakcja="elektryczna")


def test_ostrzezenie_o_krotkiej_trasie_zalezy_od_sumy_dowozow():
    zl = dict(ZL, km_drogowe=120)
    assert any("dowozy" in x for x in M.ostrzezenia(dict(zl, dowoz_nadawca_km=60, dowoz_odbiorca_km=60), P, trakcja="elektryczna"))
    assert not any("dowozy" in x for x in M.ostrzezenia(dict(zl, dowoz_nadawca_km=5, dowoz_odbiorca_km=5), P, trakcja="elektryczna"))


def test_wlasnosci_skonczone_i_nieujemne():
    for d1 in (0, 1, 50, 20000):
        for d2 in (0, 7, 20000):
            for n, v in M.oblicz_warianty(dict(ZL, dowoz_nadawca_km=d1, dowoz_odbiorca_km=d2), P, trakcja="elektryczna").items():
                assert all(math.isfinite(v[k]) and v[k] >= 0 for k in ("co2_kg", "koszt_pln", "czas_dni")), n


def test_csv_dowozy_i_bledy():
    csv = ("id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,dowoz_nadawca_km,dowoz_odbiorca_km\n"
           "1,A,B,700,20,40,,10,0\n2,A,B,700,20,40,,,\n")
    wyn = M.przetworz_csv(M.wczytaj_csv(csv.encode("utf-8")), P, {"co2": 1, "koszt": 1, "czas": 1}, trakcja="elektryczna")
    assert wyn["Intermodalny_co2_kg"].iloc[0] < wyn["Intermodalny_co2_kg"].iloc[1]
    for zle, komunikat in (("-5", "nie może być ujemna"), ("abc", "nie jest liczbą"), ("99999", "przekracza")):
        with pytest.raises(ValueError, match=komunikat):
            M.przetworz_csv(M.wczytaj_csv(csv.replace(",10,0", f",{zle},0", 1).encode("utf-8")), P, {"co2": 1, "koszt": 1, "czas": 1}, trakcja="elektryczna")


def falszywy_routing(drogi, tory):
    """Nominatim: współrzędne z nazwy; OSRM i tory: odległości z podanych słowników (klucz: 'lat1,lon1;lat2,lon2' -> m)."""
    wsp = {"Gdańsk": (54.35, 18.65), "Kutno": (52.23, 19.36), "Wrocław": (51.11, 17.03), "Poznań": (52.41, 16.93)}
    def pobierz(url):
        if "nominatim" in url:
            from urllib.parse import parse_qs, urlparse
            q = parse_qs(urlparse(url).query)["q"][0]
            for n, (la, lo) in wsp.items():
                if n in q:
                    return [{"lat": str(la), "lon": str(lo), "category": "railway", "type": "station", "name": f"{n} Główny"}]
            return []
        if "openrailrouting" in url:
            return {"paths": [{"distance": tory}]}
        return {"code": "Ok", "routes": [{"distance": drogi}]}
    return pobierz


def test_odleglosci_terminali_brak_terminali():
    assert R.odleglosci_terminali("Gdańsk", "Wrocław", "", "  ", falszywy_routing(1, 1)) == (None, None, None)


def test_odleglosci_terminali_oba_i_jeden():
    p = falszywy_routing(80_000, 450_000)
    assert R.odleglosci_terminali("Gdańsk", "Wrocław", "Kutno", "Poznań", p) == (80.0, 80.0, 450.0)
    assert R.odleglosci_terminali("Gdańsk", "Wrocław", "Kutno", "", p) == (80.0, None, 450.0)
    assert R.odleglosci_terminali("Gdańsk", "Wrocław", "", "Poznań", p) == (None, 80.0, 450.0)


def test_odleglosci_terminali_nieznana_miejscowosc_to_blad_trasy():
    with pytest.raises(R.BladTrasy):
        R.odleglosci_terminali("Gdańsk", "Wrocław", "Nieistnieje", "", falszywy_routing(1, 1))


def test_aplikacja_dowoz_wplywa_na_wynik_i_pola_sa(monkeypatch):
    at = AppTest.from_file(APP, default_timeout=30).run()
    etykiety = {x.label for x in at.text_input} | {x.label for x in at.number_input}
    assert "Terminal intermodalny nadawcy (miejscowość, opcjonalnie)" in etykiety
    assert "Dowóz do terminala nadawcy [km] (0 = domyślny)" in etykiety
    nadawca = next(x for x in at.number_input if x.label.startswith("Dowóz do terminala nadawcy"))
    odbiorca = next(x for x in at.number_input if x.label.startswith("Dowóz od terminala odbiorcy"))
    nadawca.set_value(10.0).run()
    odbiorca = next(x for x in at.number_input if x.label.startswith("Dowóz od terminala odbiorcy"))
    odbiorca.set_value(15.0).run()
    assert not at.exception
    wiersz = at.dataframe[0].value.loc["Intermodalny"]
    oczek = M.oblicz_warianty(dict(km_drogowe=700, masa_t=20, objetosc_m3=40, termin_dni=3, dowoz_nadawca_km=10, dowoz_odbiorca_km=15), P, trakcja=M.TRAKCJA_DOMYSLNA)["Intermodalny"]["co2_kg"]
    assert wiersz["CO₂e [kg]"] == pytest.approx(oczek, rel=1e-6)
