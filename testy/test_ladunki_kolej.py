"""Dodatkowe rodzaje ładunku kolejowego (GLEC v3.1, Table 4 i 5, s. 96-97): wartości, wzór polskiego miksu, użycie w modelu i CSV."""
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M

P, DF = M.wczytaj_parametry()
D = DF.set_index("klucz")
APP = str(Path(__file__).parent.parent / "app.py")
WAGI = {"co2": 1, "koszt": 1, "czas": 1}

# Przepisane wzrokowo z renderu stron 96 i 97 oryginału (g CO2e/t-km): spalinowa WTW, elektryczna total, straty sieciowe, wytwarzanie.
# Wartość „total” w oryginale bywa o 0,1 inna niż suma składników (zaokrąglenia), dlatego jest osobno.
GLEC = {
    "Samochody":                       ("samochody",       66.0, 24.7, 0.9, 23.8),
    "Chemikalia":                      ("chemikalia",      26.4, 9.9,  0.4, 9.5),
    "Węgiel i stal":                   ("wegiel_stal",     20.4, 7.6,  0.3, 7.4),
    "Materiały budowlane":             ("budowlane",       25.6, 9.6,  0.4, 9.2),
    "Wyroby gotowe":                   ("wyroby",          26.9, 10.1, 0.4, 9.7),
    "Zboża":                           ("zboza",           20.2, 7.6,  0.3, 7.3),
    "Ciągniki z naczepami na pociągu": ("ciagnik_naczepa", 62.9, 15.5, 0.9, 14.6),
    "Same naczepy na pociągu":         ("naczepa",         39.4, 9.7,  0.6, 9.2),
}
ZL = dict(km_drogowe=700, masa_t=20, objetosc_m3=0, termin_dni=None, bocznica=True)


def test_lista_ladunkow_kompletna_i_bez_powtorzen():
    assert M.LADUNKI_KOLEJ[:2] == [M.LADUNEK_SREDNI, M.LADUNEK_KONTENER]
    assert set(M.LADUNKI_KOLEJ[2:]) == set(GLEC) and len(set(M.LADUNKI_KOLEJ)) == len(M.LADUNKI_KOLEJ)


@pytest.mark.parametrize("nazwa", GLEC)
def test_wartosci_zgodne_z_tabelami_glec(nazwa):
    slug, diesel, el_total, straty, wytw = GLEC[nazwa]
    assert P[f"co2_rail_{slug}_diesel"] == pytest.approx(diesel / 1000)
    assert P[f"co2_rail_{slug}_electric"] == pytest.approx(el_total / 1000)
    pl = (wytw * M.KOBIZE_PL_KG_MWH / M.GLEC_UE_G_KWH + straty) / 1000
    assert P[f"co2_rail_{slug}_electric_pl"] == pytest.approx(pl, abs=5e-5)   # zaokrąglenie do 4 miejsc, jak w parametry.csv
    for sufiks, tabela in (("diesel", "Table 4"), ("electric", "Table 5")):
        w = D.loc[f"co2_rail_{slug}_{sufiks}"]
        assert "GLEC Framework v3.1" in w["zrodlo"] and tabela in w["zrodlo"] and w["status"].startswith("ZWERYFIKOWANO")
    w = D.loc[f"co2_rail_{slug}_electric_pl"]
    assert w["status"].startswith("SZACUNEK") and "upstream" in w["status"] and "Tabela 2" in w["zrodlo"]


def test_wzor_polskiego_miksu_zgodny_z_wierszami_sredni_i_kontener():
    assert P["co2_rail_electric_pl"] == pytest.approx((11.0 * 553 / 356.4 + 0.4) / 1000, abs=5e-5)
    assert P["co2_rail_electric_pl_kontener"] == pytest.approx((10.3 * 553 / 356.4 + 0.4) / 1000, abs=5e-5)


@pytest.mark.parametrize("nazwa", GLEC)
def test_wlasnosci_wspolczynnikow(nazwa):
    slug = GLEC[nazwa][0]
    el, pl, diesel = (P[f"co2_rail_{slug}_{s}"] for s in ("electric", "electric_pl", "diesel"))
    assert 0 < el < pl < diesel < P["co2_road"]    # kolej elektryczna < polski miks < spalinowa < droga (zestaw 34-40 t)


def test_unikalnosc_i_komplet_opisow_po_doliczeniu_ladunkow():
    assert DF["klucz"].is_unique and len(DF) == len(P)
    for kolumna in ("opis", "zrodlo", "rok", "zalozenia", "status", "jednostka"):
        assert DF[kolumna].astype(str).str.strip().str.len().gt(0).all(), kolumna
    assert (DF["wartosc"] > 0).all() and not DF["wartosc"].isna().any()


@pytest.mark.parametrize("trakcja", list(M.TRAKCJE))
@pytest.mark.parametrize("nazwa", GLEC)
def test_model_uzywa_wspolczynnika_ladunku_dla_kolei_i_kolei_z_dowozem(nazwa, trakcja):
    klucz = M.klucz_kolej(nazwa, trakcja)
    w = M.oblicz_warianty(dict(ZL, ladunek_kolej=nazwa), P, trakcja)
    d = P["dowoz_km"]
    assert w["Kolejowy"]["co2_kg"] == pytest.approx(20 * 700 * P[klucz])
    assert w["Kolej z dowozem"]["co2_kg"] == pytest.approx(20 * (d * P["co2_road"] + 700 * P[klucz]) + 20 * P["co2_transship"])
    sredni = M.oblicz_warianty(ZL, P, trakcja)
    assert w["Drogowy"] == sredni["Drogowy"] and w["Intermodalny"] == sredni["Intermodalny"]   # droga i intermodal (kontener) bez zmian


def test_klucz_kolej_dla_sredniego_i_kontenera_bez_zmian():
    for t in M.TRAKCJE:
        assert M.klucz_kolej(M.LADUNEK_SREDNI, t) == M.TRAKCJE[t]
        assert M.klucz_kolej(M.LADUNEK_KONTENER, t) == M.TRAKCJE_KONTENER[t]


def test_samochody_i_naczepy_sa_najbardziej_emisyjne_a_zboza_najmniej():
    sp = {n: P[f"co2_rail_{GLEC[n][0]}_diesel"] for n in GLEC}
    assert max(sp, key=sp.get) == "Samochody" and min(sp, key=sp.get) == "Zboża"


def test_csv_z_nowym_ladunkiem_i_nieznany_ladunek():
    naglowek = "id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,bocznica,ladunek_kolej\n"
    ok = naglowek + "1,A,B,700,20,40,,tak,Samochody\n2,A,B,700,20,40,,tak,Zboża\n"
    wyn = M.przetworz_csv(M.wczytaj_csv(ok.encode("utf-8")), P, WAGI, trakcja="elektryczna")
    assert wyn.loc[0, "Kolejowy_co2_kg"] == pytest.approx(20 * 700 * P["co2_rail_samochody_electric"])
    assert wyn.loc[1, "Kolejowy_co2_kg"] == pytest.approx(20 * 700 * P["co2_rail_zboza_electric"])
    with pytest.raises(ValueError, match="Wiersz 2: Nieznany rodzaj ładunku"):
        M.przetworz_csv(M.wczytaj_csv((naglowek + "1,A,B,700,20,40,,tak,Węgiel brunatny\n").encode("utf-8")), P, WAGI, trakcja="elektryczna")


def test_wybor_ladunku_w_aplikacji_zmienia_wynik_kolei():
    at = AppTest.from_file(APP, default_timeout=60).run()
    ladunek = next(s for s in at.selectbox if s.label == "Ładunek na kolei")
    assert list(ladunek.options) == M.LADUNKI_KOLEJ
    next(c for c in at.checkbox if "Nadawca" in c.label).check()
    next(c for c in at.checkbox if "Odbiorca" in c.label).check().run()
    przed = at.dataframe[0].value.loc["Kolejowy", "CO₂e [kg]"]
    next(s for s in at.selectbox if s.label == "Ładunek na kolei").set_value("Samochody").run()
    assert not at.exception
    po = at.dataframe[0].value.loc["Kolejowy", "CO₂e [kg]"]
    klucz = lambda l: P[M.klucz_kolej(l, M.TRAKCJA_DOMYSLNA)]  # noqa: E731
    assert po == pytest.approx(przed * klucz("Samochody") / klucz(M.LADUNEK_SREDNI), rel=1e-6)
