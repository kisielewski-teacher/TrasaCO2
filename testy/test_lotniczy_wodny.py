"""Warianty lotniczy i wodny śródlądowy (GLEC v3.1 Table 1 s. 93 i Table 2 s. 94): wartości, wzory, dostępność, CSV, PDF, aplikacja."""
import io
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M
from trasaco2.report import raport_pdf

P, DF = M.wczytaj_parametry()
OPL = P["udzial_drog_as"] * P["etoll_2027_od12_e5_as"] + P["udzial_drog_gpg"] * P["etoll_2027_od12_e5_gpg"]   # e-TOLL za km, 1 pojazd, zestaw, EURO 5+
D = DF.set_index("klucz")
APP = str(Path(__file__).parent.parent / "app.py")
WAGI = {"co2": 1, "koszt": 1, "czas": 1}
ZL = dict(km_drogowe=700, masa_t=20, objetosc_m3=0, termin_dni=None, bocznica=True)
L, W = "Lotniczy", "Wodny śródlądowy"


@pytest.mark.parametrize("klucz,wartosc,tabela", [("co2_air_krotki", 1.363, "Table 1"), ("co2_air_daleki", 0.788, "Table 1"),
                                                   ("co2_water", 0.0214, "Table 2"), ("prog_lot_km", 1500, "Table 1"), ("dodatek_lot_km", 95, "s. 93")])
def test_wartosci_zgodne_z_glec(klucz, wartosc, tabela):
    assert P[klucz] == pytest.approx(wartosc)
    assert "GLEC Framework v3.1" in D.loc[klucz, "zrodlo"] and tabela in D.loc[klucz, "zrodlo"]
    assert D.loc[klucz, "status"].startswith("ZWERYFIKOWANO")


def test_parametry_przykladowe_maja_status_przyklad():
    for k in ("wsp_lot", "wsp_woda", "koszt_air", "koszt_water", "predkosc_air", "predkosc_water", "czas_air_obsluga"):
        assert D.loc[k, "status"].startswith("PRZYKŁAD"), k


def test_dostepnosc_domyslnie_niedostepne_i_odblokowanie_flagami():
    w = M.oblicz_warianty(ZL, P)
    assert not w[L]["dostepny"] and not w[W]["dostepny"]
    w = M.oblicz_warianty(dict(ZL, lotnisko="tak"), P)
    assert w[L]["dostepny"] and not w[W]["dostepny"]
    w = M.oblicz_warianty(dict(ZL, droga_wodna=True), P)
    assert w[W]["dostepny"] and not w[L]["dostepny"]


@pytest.mark.parametrize("km_lot", [None, 300, 1499, 1501, 4000])
def test_wzor_lotniczy(km_lot):
    w = M.oblicz_warianty(dict(ZL, lotnisko="tak", km_lotnicze=km_lot), P)[L]
    kl = km_lot or 700 * P["wsp_lot"]
    wsp = P["co2_air_krotki"] if kl < 1500 else P["co2_air_daleki"]
    d = P["dowoz_km"]
    assert w["co2_kg"] == pytest.approx(20 * (2 * d * P["co2_road"] + (kl + 95) * wsp) + 2 * 20 * P["co2_transship"])
    assert w["koszt_pln"] == pytest.approx(20 * (2 * d * P["koszt_road"] + (kl + 95) * P["koszt_air"]) + 2 * 20 * P["koszt_transship"] + 2 * d * OPL)
    assert w["czas_dni"] == pytest.approx((2 * d / P["predkosc_road"] + (kl + 95) / P["predkosc_air"] + 2 * P["czas_air_obsluga"]) / 24)


@pytest.mark.parametrize("km_w", [None, 200, 1500])
def test_wzor_wodny(km_w):
    w = M.oblicz_warianty(dict(ZL, droga_wodna="tak", km_wodne=km_w), P)[W]
    kw = km_w or 700 * P["wsp_woda"]
    d = P["dowoz_km"]
    assert w["co2_kg"] == pytest.approx(20 * (2 * d * P["co2_road"] + kw * P["co2_water"]) + 2 * 20 * P["co2_transship"])
    assert w["czas_dni"] == pytest.approx((2 * d / P["predkosc_road"] + kw / P["predkosc_water"] + 2 * P["czas_transship"]) / 24)


def test_wlasnosci_na_dlugiej_trasie_lot_najbrudniejszy_i_najszybszy_woda_najtansza():
    w = M.oblicz_warianty(dict(ZL, km_drogowe=1500, lotnisko=True, droga_wodna=True, bocznica=True), P)
    assert w["Intermodalny"]["co2_kg"] < w[W]["co2_kg"] < w["Drogowy"]["co2_kg"] < w[L]["co2_kg"]   # kolej (GLEC 10,7 g) czystsza od żeglugi (21,4 g)
    assert w[L]["czas_dni"] < w["Drogowy"]["czas_dni"] < w[W]["czas_dni"]
    assert w[L]["koszt_pln"] > w["Drogowy"]["koszt_pln"] > w[W]["koszt_pln"]


@pytest.mark.parametrize("km", [1, 50, 700, 1600, 20000])
def test_brak_nan_i_wartosci_dodatnie(km):
    w = M.oblicz_warianty(dict(ZL, km_drogowe=km, lotnisko=True, droga_wodna=True), P)
    for n in (L, W):
        assert all(v > 0 and v == v for v in (w[n]["co2_kg"], w[n]["koszt_pln"], w[n]["czas_dni"]))


def test_chlodnia_podwyzsza_tylko_dowoz_drogowy():
    z = dict(ZL, lotnisko=True, droga_wodna=True)
    a, b = M.oblicz_warianty(z, P), M.oblicz_warianty(dict(z, chlodnia="tak"), P)
    d = P["dowoz_km"]
    for n in (L, W):
        assert b[n]["co2_kg"] - a[n]["co2_kg"] == pytest.approx(20 * 2 * d * P["co2_road"] * 0.12)
        assert b[n]["koszt_pln"] == a[n]["koszt_pln"]


def test_niedostepny_wariant_nie_jest_rekomendowany_a_dostepny_moze_byc():
    assert M.ranking(M.oblicz_warianty(ZL, P), WAGI)[W] is None
    z = dict(ZL, km_drogowe=1500, droga_wodna=True, bocznica=False)   # bez bocznic kolej niedostępna
    o = M.ranking(M.oblicz_warianty(z, P), dict(co2=10, koszt=1, czas=0))
    assert o[W] is not None and o[L] is None and o["Kolejowy"] is None


def test_csv_z_nowymi_kolumnami_i_bledami():
    nagl = "id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,lotnisko,droga_wodna,km_lotnicze,km_wodne\n"
    wyn = M.przetworz_csv(M.wczytaj_csv((nagl + "1,A,B,700,20,40,,tak,nie,500,\n2,A,B,700,20,40,,nie,tak,,900\n3,A,B,700,20,40,,,,,\n").encode()), P, WAGI)
    assert wyn.loc[0, f"{L}_dostepny"] and not wyn.loc[0, f"{W}_dostepny"]
    assert wyn.loc[1, f"{W}_dostepny"] and not wyn.loc[1, f"{L}_dostepny"]
    assert not wyn.loc[2, f"{L}_dostepny"] and not wyn.loc[2, f"{W}_dostepny"]
    assert wyn.loc[0, f"{L}_co2_kg"] == pytest.approx(M.oblicz_warianty(dict(ZL, lotnisko=True, km_lotnicze=500, objetosc_m3=40), P)[L]["co2_kg"])
    with pytest.raises(ValueError, match="Wiersz 2"):
        M.przetworz_csv(M.wczytaj_csv((nagl + "1,A,B,700,20,40,,tak,nie,-5,\n").encode()), P, WAGI)


def test_scenariusz_zmiana_na_wodny_tylko_gdy_dostepny():
    nagl = "id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,droga_wodna\n"
    wyn = M.przetworz_csv(M.wczytaj_csv((nagl + "1,A,B,700,20,40,,tak\n2,A,B,700,20,40,,nie\n").encode()), P, WAGI)
    sc, ile = M.scenariusz(wyn, W)
    assert ile == 1 and sc.loc[0, "scenariusz"] == W and sc.loc[1, "scenariusz"] == "Drogowy"


def test_raport_pdf_pokazuje_przyczyne_niedostepnosci():
    from pypdf import PdfReader
    zl = dict(ZL, skad="A", dokad="B")
    w = M.oblicz_warianty(zl, P)
    pdf = raport_pdf(zl, w, M.ranking(w, WAGI), WAGI, "elektryczna", DF, parametry=P)
    t = " ".join(" ".join(p.extract_text().split()) for p in PdfReader(io.BytesIO(pdf)).pages)
    assert "Lotniczy" in t and "brak lotniska" in t and "brak drogi wodnej" in t


def test_aplikacja_pola_odblokowuja_warianty():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert not at.dataframe[0].value.loc[L, "Dostępny"]
    next(c for c in at.checkbox if c.label.startswith("Lotnisko cargo")).check().run()
    next(c for c in at.checkbox if c.label.startswith("Droga wodna")).check().run()
    assert not at.exception
    t = at.dataframe[0].value
    assert t.loc[L, "Dostępny"] and t.loc[W, "Dostępny"]


# Przepisane wzrokowo z renderów stron 93 i 94 (g CO2e/t-km, WTW).
STATKI_GLEC = {"Statek motorowy do 50 m": 77.1, "Statek motorowy 50–80 m": 33.9, "Statek motorowy 85–110 m": 21.4, "Statek motorowy 135 m": 21.8,
               "Zestaw sprzężony 163–185 m": 19.7, "Tankowiec": 24.7, "Kontenerowiec 110 m": 29.3, "Kontenerowiec 135 m": 22.6}
LOTY_GLEC = {"Nieznany (średnia)": (1363, 788), "Frachtowiec": (1516, 608), "Ładunek w luku pasażerskim": (1239, 936)}


@pytest.mark.parametrize("nazwa", STATKI_GLEC)
def test_typy_statkow_zgodne_z_glec(nazwa):
    assert P[M.STATKI[nazwa]] == pytest.approx(STATKI_GLEC[nazwa] / 1000)
    assert D.loc[M.STATKI[nazwa], "status"].startswith("ZWERYFIKOWANO") and "Table 2" in D.loc[M.STATKI[nazwa], "zrodlo"]
    d = P["dowoz_km"]
    w = M.oblicz_warianty(dict(ZL, droga_wodna=True, statek=nazwa, km_wodne=500), P)[W]
    assert w["co2_kg"] == pytest.approx(20 * (2 * d * P["co2_road"] + 500 * STATKI_GLEC[nazwa] / 1000) + 2 * 20 * P["co2_transship"])
    assert set(M.STATKI) == set(STATKI_GLEC)


@pytest.mark.parametrize("nazwa", LOTY_GLEC)
@pytest.mark.parametrize("km_lot", [400, 3000])
def test_rodzaje_lotu_zgodne_z_glec(nazwa, km_lot):
    kr, dl = LOTY_GLEC[nazwa]
    for suf, g in (("krotki", kr), ("daleki", dl)):
        assert P[M.LOTY[nazwa] + "_" + suf] == pytest.approx(g / 1000)
    d = P["dowoz_km"]
    w = M.oblicz_warianty(dict(ZL, lotnisko=True, rodzaj_lotu=nazwa, km_lotnicze=km_lot), P)[L]
    g = kr if km_lot < 1500 else dl
    assert w["co2_kg"] == pytest.approx(20 * (2 * d * P["co2_road"] + (km_lot + 95) * g / 1000) + 2 * 20 * P["co2_transship"])
    assert set(M.LOTY) == set(LOTY_GLEC)


def test_frachtowiec_gorszy_na_krotkiej_a_luk_na_dlugiej():
    ko = lambda rodzaj, km: M.oblicz_warianty(dict(ZL, lotnisko=True, rodzaj_lotu=rodzaj, km_lotnicze=km), P)[L]["co2_kg"]  # noqa: E731
    assert ko("Frachtowiec", 500) > ko("Ładunek w luku pasażerskim", 500)
    assert ko("Frachtowiec", 3000) < ko("Ładunek w luku pasażerskim", 3000)


@pytest.mark.parametrize("pole,zla", [("statek", "Barka"), ("rodzaj_lotu", "Dron")])
def test_nieznany_typ_to_blad_po_polsku_a_puste_to_domyslny(pole, zla):
    with pytest.raises(ValueError, match="Nieznany"):
        M.oblicz_warianty(dict(ZL, **{pole: zla}), P)
    assert M.oblicz_warianty(dict(ZL, **{pole: ""}), P) == M.oblicz_warianty(ZL, P)
    nagl = f"id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,{pole}\n"
    with pytest.raises(ValueError, match="Wiersz 2: Nieznany"):
        M.przetworz_csv(M.wczytaj_csv((nagl + f"1,A,B,700,20,40,,{zla}\n").encode()), P, WAGI)


def test_wybor_w_aplikacji_zmienia_wynik():
    at = AppTest.from_file(APP, default_timeout=60).run()
    next(c for c in at.checkbox if c.label.startswith("Droga wodna")).check().run()
    przed = at.dataframe[0].value.loc[W, "CO₂e [kg]"]
    next(s for s in at.selectbox if s.label == "Typ statku śródlądowego").set_value("Statek motorowy do 50 m").run()
    assert not at.exception and at.dataframe[0].value.loc[W, "CO₂e [kg]"] > przed
    next(s for s in at.selectbox if s.label == "Rodzaj przewozu lotniczego").set_value("Frachtowiec").run()
    assert not at.exception


# --- wariant morski (GLEC Table 13 s. 105: masowce VLSFO z 15% DAF; Table 14 s. 109: kontenerowiec, średnia branży, na TEU-km) ---
MORSKI = "Morski"
MASOWCE_GLEC = {"Masowiec do 10 tys. dwt": 36.9, "Masowiec 10–35 tys. dwt": 10.1, "Masowiec 35–60 tys. dwt": 7.4,
                "Masowiec 60–100 tys. dwt": 6.1, "Masowiec 100–200 tys. dwt": 4.1, "Masowiec powyżej 200 tys. dwt": 3.7}


def test_morski_wartosci_i_zrodla():
    assert P["co2_sea_teu"] == pytest.approx(0.0727) and "Table 14" in D.loc["co2_sea_teu", "zrodlo"]
    assert D.loc["t_na_teu", "status"].startswith("PRZYKŁAD")
    assert set(M.STATKI_MORSKIE) == {M.STATEK_MORSKI_DOMYSLNY, *MASOWCE_GLEC}
    for nazwa, g in MASOWCE_GLEC.items():
        k = M.STATKI_MORSKIE[nazwa]
        assert P[k] == pytest.approx(g / 1000) and "Table 13" in D.loc[k, "zrodlo"] and D.loc[k, "status"].startswith("ZWERYFIKOWANO")
    for k in ("wsp_morze", "koszt_sea", "predkosc_sea", "czas_port_morski"):
        assert D.loc[k, "status"].startswith("PRZYKŁAD")


@pytest.mark.parametrize("nazwa", list(M.STATKI_MORSKIE))
@pytest.mark.parametrize("km_m", [None, 1000, 9000])
def test_wzor_morski(nazwa, km_m):
    w = M.oblicz_warianty(dict(ZL, port_morski="tak", statek_morski=nazwa, km_morskie=km_m), P)[MORSKI]
    f = P["co2_sea_teu"] / P["t_na_teu"] if nazwa == M.STATEK_MORSKI_DOMYSLNY else MASOWCE_GLEC[nazwa] / 1000
    km_ = km_m or 700 * P["wsp_morze"]
    d = P["dowoz_km"]
    assert w["co2_kg"] == pytest.approx(20 * (2 * d * P["co2_road"] + km_ * f) + 2 * 20 * P["co2_transship"])
    assert w["czas_dni"] == pytest.approx((2 * d / P["predkosc_road"] + km_ / P["predkosc_sea"] + 2 * P["czas_port_morski"]) / 24)
    assert w["dostepny"] and not M.oblicz_warianty(ZL, P)[MORSKI]["dostepny"]


def test_morski_najwolniejszy_i_wieksze_masowce_czystsze():
    w = M.oblicz_warianty(dict(ZL, km_drogowe=1500, port_morski=True, droga_wodna=True, lotnisko=True), P)
    assert w[MORSKI]["czas_dni"] > w["Drogowy"]["czas_dni"] and w[MORSKI]["koszt_pln"] < w["Drogowy"]["koszt_pln"]
    co2 = [M.oblicz_warianty(dict(ZL, port_morski=True, statek_morski=n), P)[MORSKI]["co2_kg"] for n in MASOWCE_GLEC]
    assert co2 == sorted(co2, reverse=True)


def test_morski_nieznany_rodzaj_i_csv():
    with pytest.raises(ValueError, match="Nieznany rodzaj statku morskiego"):
        M.oblicz_warianty(dict(ZL, statek_morski="Żaglówka"), P)
    nagl = "id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,port_morski,km_morskie,statek_morski\n"
    wyn = M.przetworz_csv(M.wczytaj_csv((nagl + "1,A,B,700,20,40,,tak,800,Masowiec 10–35 tys. dwt\n2,A,B,700,20,40,,,,\n").encode()), P, WAGI)
    assert wyn.loc[0, f"{MORSKI}_dostepny"] and not wyn.loc[1, f"{MORSKI}_dostepny"]
    with pytest.raises(ValueError, match="Wiersz 2"):
        M.przetworz_csv(M.wczytaj_csv((nagl + "1,A,B,700,20,40,,tak,-1,\n").encode()), P, WAGI)


def test_morski_w_raporcie_i_aplikacji():
    from pypdf import PdfReader
    zl = dict(ZL, skad="A", dokad="B")
    w = M.oblicz_warianty(zl, P)
    pdf = raport_pdf(zl, w, M.ranking(w, WAGI), WAGI, "elektryczna", DF, parametry=P)
    assert "brak portu" in " ".join(" ".join(p.extract_text().split()) for p in PdfReader(io.BytesIO(pdf)).pages)
    at = AppTest.from_file(APP, default_timeout=60).run()
    next(c for c in at.checkbox if c.label.startswith("Port morski")).check().run()
    assert not at.exception and at.dataframe[0].value.loc[MORSKI, "Dostępny"]
    przed = at.dataframe[0].value.loc[MORSKI, "CO₂e [kg]"]
    next(s for s in at.selectbox if s.label == "Rodzaj statku morskiego").set_value("Masowiec do 10 tys. dwt").run()
    assert not at.exception and at.dataframe[0].value.loc[MORSKI, "CO₂e [kg]"] > przed
