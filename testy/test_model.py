import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M
from trasaco2.report import raport_pdf

P, DF = M.wczytaj_parametry()
OPL = P["udzial_drog_as"] * P["etoll_2027_od12_e5_as"] + P["udzial_drog_gpg"] * P["etoll_2027_od12_e5_gpg"]   # e-TOLL za km, 1 pojazd, zestaw, EURO 5+
Z = dict(skad="A", dokad="B", km_drogowe=700.0, masa_t=20.0, objetosc_m3=40.0, termin_dni=3.0, bocznica=True)


def test_drogowy_to_tkm_razy_wspolczynnik():
    w = M.oblicz_warianty(Z, P, trakcja="elektryczna")
    assert w["Drogowy"]["co2_kg"] == pytest.approx(20 * 700 * P["co2_road"])


def test_kolej_elektryczna_mniej_niz_spalinowa():
    e = M.oblicz_warianty(Z, P, "elektryczna")["Kolejowy"]["co2_kg"]
    s = M.oblicz_warianty(Z, P, "spalinowa")["Kolejowy"]["co2_kg"]
    assert e < s


def test_masa_rozliczeniowa_z_objetosci():
    z = dict(Z, masa_t=1.0, objetosc_m3=40.0)  # 40 m3 * 0.25 = 10 t
    assert M.oblicz_warianty(z, P, trakcja="elektryczna")["Drogowy"]["koszt_pln"] == pytest.approx(10 * 700 * P["koszt_road"] + 700 * OPL)


def test_termin_odrzuca_wolne_warianty():
    w = M.oblicz_warianty(dict(Z, termin_dni=1.0), P, trakcja="elektryczna")  # 700 km / 50 km/h = 14 h
    assert w["Drogowy"]["na_czas"] and not w["Kolejowy"]["na_czas"]
    assert M.ranking(w, dict(co2=1, koszt=1, czas=1))["Kolejowy"] is None


def test_wagi_zmieniaja_rekomendacje():
    w = M.oblicz_warianty(dict(Z, termin_dni=None), P, trakcja="elektryczna")
    assert M.najlepszy(w, dict(co2=10, koszt=0, czas=0)) != M.najlepszy(w, dict(co2=0, koszt=0, czas=10))


def test_bledne_dane():
    with pytest.raises(ValueError):
        M.oblicz_warianty(dict(Z, masa_t=0), P, trakcja="elektryczna")
    with pytest.raises(ValueError):
        M.ranking(M.oblicz_warianty(Z, P, trakcja="elektryczna"), dict(co2=0, koszt=0, czas=0))


def test_csv_i_scenariusz():
    df = pd.DataFrame([dict(id=1, skad="A", dokad="B", km_drogowe=700, masa_t=20, objetosc_m3=40, termin_dni=10, bocznica="tak"),
                       dict(id=2, skad="A", dokad="C", km_drogowe=100, masa_t=5, objetosc_m3=10, termin_dni=10, bocznica="tak")])
    wyn = M.przetworz_csv(df, P, dict(co2=1, koszt=0, czas=0), trakcja="elektryczna")
    sc, ile = M.scenariusz(wyn, "Kolejowy", min_km=300)
    assert ile == 1 and sc.co2_scen.sum() < sc.co2_baza.sum()
    with pytest.raises(ValueError, match="Brak kolumn"):
        M.przetworz_csv(df.drop(columns="masa_t"), P, dict(co2=1, koszt=1, czas=1), trakcja="elektryczna")


def test_odchylenie():
    assert M.odchylenie_proc(110, 100) == pytest.approx(10)


def test_pdf_sie_buduje():
    w = M.oblicz_warianty(Z, P, trakcja="elektryczna")
    pdf = raport_pdf(Z, w, M.ranking(w, dict(co2=1, koszt=1, czas=1)), dict(co2=1, koszt=1, czas=1), "elektryczna", DF)
    assert pdf.startswith(b"%PDF")


def test_puste_pola_csv_nie_daja_nan():
    df = pd.DataFrame([dict(id=1, skad="A", dokad="B", km_drogowe=700, masa_t=20, objetosc_m3=None,
                            termin_dni=None, km_kolejowe=None, bocznica="tak")])
    wyn = M.przetworz_csv(df, P, dict(co2=1, koszt=1, czas=1), trakcja="elektryczna")
    liczby = wyn.select_dtypes("number")
    assert not liczby.isna().any().any()
    assert wyn.loc[0, "Kolejowy_co2_kg"] == pytest.approx(20 * 700 * P["co2_rail_electric"])


def test_kolej_wymaga_bocznicy():
    w = M.oblicz_warianty(dict(Z, bocznica=False, termin_dni=None), P, trakcja="elektryczna")   # bez terminu: intermodalny z oczekiwaniem na pociąg trwa dłużej niż 3 dni
    assert not w["Kolejowy"]["dostepny"]
    assert w["Drogowy"]["dostepny"] and w["Intermodalny"]["dostepny"]
    assert M.ranking(w, dict(co2=1, koszt=1, czas=1))["Kolejowy"] is None
    assert M.najlepszy(w, dict(co2=10, koszt=0, czas=0)) == "Intermodalny"


def test_brak_pola_bocznica_to_brak_bocznicy():
    z = {k: v for k, v in Z.items() if k != "bocznica"}
    assert not M.oblicz_warianty(z, P, trakcja="elektryczna")["Kolejowy"]["dostepny"]


@pytest.mark.parametrize("wartosc,oczekiwane", [("tak", True), ("TAK", True), ("1", True), (1, True), (True, True),
                                                ("true", True), ("nie", False), ("", False), (None, False),
                                                (float("nan"), False), (0, False), ("xyz", False)])
def test_parsowanie_bocznicy(wartosc, oczekiwane):
    assert M.czy_tak(wartosc) is oczekiwane


def test_scenariusz_pomija_zlecenia_bez_bocznicy_przy_zmianie_na_kolej():
    df = pd.DataFrame([dict(id=1, skad="A", dokad="B", km_drogowe=700, masa_t=20, objetosc_m3=40, termin_dni=10, bocznica="nie"),
                       dict(id=2, skad="A", dokad="C", km_drogowe=700, masa_t=20, objetosc_m3=40, termin_dni=10, bocznica="tak")])
    wyn = M.przetworz_csv(df, P, dict(co2=1, koszt=1, czas=1), trakcja="elektryczna")
    _, ile = M.scenariusz(wyn, "Kolejowy")
    assert ile == 1


# --- bocznica po jednej stronie: wariant „Kolej z dowozem” ---
def _w(nadawca, odbiorca, **kw):
    z = {k: v for k, v in Z.items() if k != "bocznica"}
    return M.oblicz_warianty(dict(z, bocznica_nadawca=nadawca, bocznica_odbiorca=odbiorca, **kw), P, trakcja="elektryczna")


@pytest.mark.parametrize("nadawca,odbiorca,kolej,z_dowozem", [
    (True, True, True, False), (True, False, False, True), (False, True, False, True), (False, False, False, False)])
def test_dostepnosc_wariantow_kolejowych(nadawca, odbiorca, kolej, z_dowozem):
    w = _w(nadawca, odbiorca)
    assert w["Kolejowy"]["dostepny"] is kolej
    assert w["Kolej z dowozem"]["dostepny"] is z_dowozem
    assert w["Drogowy"]["dostepny"] and w["Intermodalny"]["dostepny"]


def test_kolej_z_dowozem_to_jeden_dowoz_i_jeden_przeladunek():
    w = _w(True, False)["Kolej z dowozem"]
    masa, rozl, km, d = 20.0, 20.0, 700.0, P["dowoz_km"]
    assert w["co2_kg"] == pytest.approx(masa * (d * P["co2_road"] + km * P["co2_rail_electric"]) + masa * P["co2_transship"])
    assert w["koszt_pln"] == pytest.approx(rozl * (d * P["koszt_road"] + km * P["koszt_rail"]) + rozl * (P["koszt_transship"] + P["koszt_bocznica"]) + d * OPL)
    assert w["czas_dni"] * 24 == pytest.approx(d / P["predkosc_road"] + km / P["predkosc_rail"] + P["czas_transship"] + P["oczekiwanie_pociag_h"])


def test_kolej_z_dowozem_jest_pomiedzy_koleja_a_intermodalnym():
    w = _w(True, False, termin_dni=None)
    for pole in ("co2_kg", "koszt_pln", "czas_dni"):
        assert w["Kolejowy"][pole] < w["Kolej z dowozem"][pole] < w["Intermodalny"][pole]


def test_stare_pole_bocznica_dotyczy_obu_stron_a_nowe_je_nadpisuje():
    z = dict(Z, bocznica="tak")
    assert M.bocznice(z) == (True, True)
    assert M.bocznice(dict(z, bocznica_odbiorca="nie")) == (True, False)
    assert M.bocznice(dict(z, bocznica_nadawca=float("nan"))) == (True, True)  # puste pole = użyj starego
    assert M.bocznice({}) == (False, False)


def test_ranking_pomija_niedostepna_kolej_z_dowozem():
    w = _w(False, False, termin_dni=None)
    oceny = M.ranking(w, dict(co2=1, koszt=1, czas=1))
    assert oceny["Kolej z dowozem"] is None and oceny["Kolejowy"] is None
    assert oceny["Drogowy"] is not None and oceny["Intermodalny"] is not None


def test_csv_z_osobnymi_bocznicami_i_scenariusz():
    df = pd.DataFrame([
        dict(id=1, skad="A", dokad="B", km_drogowe=700, masa_t=20, objetosc_m3=40, termin_dni=10, bocznica_nadawca="tak", bocznica_odbiorca="nie"),
        dict(id=2, skad="A", dokad="C", km_drogowe=700, masa_t=20, objetosc_m3=40, termin_dni=10, bocznica_nadawca="nie", bocznica_odbiorca="nie")])
    wyn = M.przetworz_csv(df, P, dict(co2=1, koszt=0, czas=0), trakcja="elektryczna")
    assert list(wyn["Kolej z dowozem_dostepny"]) == [True, False]
    assert wyn.loc[0, "rekomendacja"] == "Kolej z dowozem"
    _, ile = M.scenariusz(wyn, "Kolej z dowozem")
    assert ile == 1


def test_pdf_dla_zlecenia_z_jedna_bocznica_i_bez():
    for nadawca, odbiorca in [(True, False), (False, False)]:
        z = dict(Z, bocznica_nadawca=nadawca, bocznica_odbiorca=odbiorca)
        w = M.oblicz_warianty(z, P, trakcja="elektryczna")
        pdf = raport_pdf(z, w, M.ranking(w, dict(co2=1, koszt=1, czas=1)), dict(co2=1, koszt=1, czas=1), "elektryczna", DF)
        assert pdf.startswith(b"%PDF")


# --- ostrzeżenia o krótkich trasach ---
def test_ostrzezenie_gdy_trasa_krotsza_niz_dwa_dowozy():
    o = M.ostrzezenia(dict(Z, km_drogowe=80.0), P, trakcja="elektryczna")  # 2 x dowoz_km (50) = 100 km > trasa
    assert len(o) == 1 and "dowozy" in o[0].lower() and "Intermodalny" in o[0]


def test_ostrzezenie_gdy_trasa_krotsza_niz_prog_kolei_liczony_z_modelu():
    z = dict(Z, bocznica=False)
    prog = M.progi_oplacalnosci(z, P, trakcja="elektryczna")["Intermodalny"]["koszt"]
    o = M.ostrzezenia(dict(z, km_drogowe=prog - 5), P, trakcja="elektryczna")
    assert len(o) == 1 and "próg opłacalności" in o[0] and f"{prog:.0f}" in o[0]


def test_brak_ostrzezenia_na_dlugiej_trasie():
    z = dict(Z, bocznica=False)
    prog = M.progi_oplacalnosci(z, P, trakcja="elektryczna")["Intermodalny"]["koszt"]
    assert M.ostrzezenia(dict(z, km_drogowe=prog + 5), P, trakcja="elektryczna") == []


def test_ostrzezenia_dla_granicy_dwoch_dowozow():
    assert M.ostrzezenia(dict(Z, km_drogowe=2 * P["dowoz_km"]), P, trakcja="elektryczna")  # równo 100 km: dowóz = cała trasa, nadal ostrzeżenie
    assert len(M.ostrzezenia(dict(Z, km_drogowe=2 * P["dowoz_km"] - 0.1), P, trakcja="elektryczna")) == 1


def test_csv_ma_kolumne_ostrzezenie():
    df = pd.DataFrame([dict(id=1, skad="A", dokad="B", km_drogowe=60, masa_t=5, objetosc_m3=10, termin_dni=5),
                       dict(id=2, skad="A", dokad="C", km_drogowe=900, masa_t=5, objetosc_m3=10, termin_dni=5)])
    wyn = M.przetworz_csv(df, P, dict(co2=1, koszt=1, czas=1), trakcja="elektryczna")
    assert wyn.loc[0, "ostrzezenie"] and not wyn.loc[1, "ostrzezenie"]


def test_stala_min_km_kolej_nie_istnieje_juz():
    assert "min_km_kolej" not in P


# --- rodzaje trakcji ---
def test_trakcje_i_ich_wspolczynniki():
    assert list(M.TRAKCJE) == ["elektryczna", "elektryczna (Polska)", "elektryczna (Polska, CO₂e)", "spalinowa"]
    co2 = {t: M.oblicz_warianty(Z, P, t)["Kolejowy"]["co2_kg"] for t in M.TRAKCJE}
    assert co2["elektryczna"] < co2["elektryczna (Polska)"] < co2["elektryczna (Polska, CO₂e)"] < co2["spalinowa"]
    assert co2["elektryczna (Polska)"] == pytest.approx(20 * 700 * P["co2_rail_electric_pl"])


def test_nieznana_trakcja_to_blad_a_nie_cichy_diesel():
    with pytest.raises(ValueError, match="trakcj"):
        M.oblicz_warianty(Z, P, "parowa")


@pytest.mark.parametrize("trakcja,klucz_sr,klucz_kont", [
    ("elektryczna", "co2_rail_electric", "co2_rail_electric_kontener"),
    ("elektryczna (Polska)", "co2_rail_electric_pl", "co2_rail_electric_pl_kontener"),
    ("elektryczna (Polska, CO₂e)", "co2_rail_electric_pl_co2e", "co2_rail_electric_pl_co2e_kontener"),
    ("spalinowa", "co2_rail_diesel", "co2_rail_diesel_kontener")])
def test_intermodal_uzywa_wartosci_kontenerowych_a_kolej_srednich(trakcja, klucz_sr, klucz_kont):
    zl = dict(km_drogowe=700, masa_t=20, objetosc_m3=0, termin_dni=None)
    w = M.oblicz_warianty(zl, P, trakcja)
    d = P["dowoz_km"]
    assert w["Intermodalny"]["co2_kg"] == pytest.approx(20 * (2 * d * P["co2_road"] + 700 * P[klucz_kont]) + 2 * 20 * P["co2_transship"])
    assert w["Kolejowy"]["co2_kg"] == pytest.approx(20 * 700 * P[klucz_sr])
    assert w["Kolej z dowozem"]["co2_kg"] == pytest.approx(20 * (d * P["co2_road"] + 700 * P[klucz_sr]) + 20 * P["co2_transship"])
