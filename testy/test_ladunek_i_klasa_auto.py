"""Automatyczny dobór klasy pojazdu z masy i rodzaj ładunku na kolei (średni / kontener)."""
import io
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M
from trasaco2.report import raport_pdf

P, DF = M.wczytaj_parametry()
APP = str(Path(__file__).parent.parent / "app.py")
ZL = dict(km_drogowe=700, masa_t=20, objetosc_m3=0, termin_dni=None, bocznica=True)
WAGI = {"co2": 1, "koszt": 1, "czas": 1}


@pytest.mark.parametrize("masa,klasa", [(0.1, "Sztywna 3,5–7,5 t"), (3.0, "Sztywna 3,5–7,5 t"), (3.01, "Sztywna 7,5–12 t"),
                                        (6, "Sztywna 7,5–12 t"), (11, "Sztywna 12–20 t"), (15, "Sztywna 20–26 t"),
                                        (20, "Sztywna 26–32 t"), (24, "Zestaw do 34 t"), (24.01, M.KLASA_DOMYSLNA),
                                        (26, M.KLASA_DOMYSLNA), (500, M.KLASA_DOMYSLNA)])
def test_klasa_z_masy_granice(masa, klasa):
    assert M.klasa_z_masy(masa) == klasa


def test_klasa_z_masy_nie_maleje_ze_wzrostem_masy_i_jest_znana():
    kolejnosc = list(M.KLASY_POJAZDU)[::-1]   # od najmniejszej do największej
    poprzednia = 0
    for masa in [x / 10 for x in range(1, 400)]:
        k = M.klasa_z_masy(masa)
        assert k in M.KLASY_POJAZDU
        i = kolejnosc.index(k)
        assert i >= poprzednia
        poprzednia = i


def test_auto_liczy_jak_wybrana_klasa():
    for masa in (2, 8, 12, 18, 22, 30):
        auto = M.oblicz_warianty(dict(ZL, masa_t=masa, klasa_pojazdu=M.KLASA_AUTO), P, trakcja="elektryczna")
        reczna = M.oblicz_warianty(dict(ZL, masa_t=masa, klasa_pojazdu=M.klasa_z_masy(masa)), P, trakcja="elektryczna")
        assert auto == reczna


def test_mala_przesylka_auto_emituje_wiecej_na_tkm_niz_zestaw():
    auto = M.oblicz_warianty(dict(ZL, masa_t=2, klasa_pojazdu=M.KLASA_AUTO), P, trakcja="elektryczna")["Drogowy"]["co2_kg"]
    zestaw = M.oblicz_warianty(dict(ZL, masa_t=2), P, trakcja="elektryczna")["Drogowy"]["co2_kg"]
    assert auto == pytest.approx(2 * 700 * 0.335) and auto > zestaw


def test_klasa_efektywna_i_bledy():
    assert M.klasa_efektywna(dict(masa_t=5)) == M.KLASA_DOMYSLNA
    assert M.klasa_efektywna(dict(masa_t=5, klasa_pojazdu=float("nan"))) == M.KLASA_DOMYSLNA
    with pytest.raises(ValueError, match="Automatycznie z masy"):   # komunikat zawiera opcję automatyczną
        M.klasa_efektywna(dict(masa_t=5, klasa_pojazdu="Rower"))


@pytest.mark.parametrize("trakcja,sr,kont", [("elektryczna", "co2_rail_electric", "co2_rail_electric_kontener"),
                                             ("elektryczna (Polska)", "co2_rail_electric_pl", "co2_rail_electric_pl_kontener"),
                                             ("spalinowa", "co2_rail_diesel", "co2_rail_diesel_kontener")])
def test_ladunek_kontener_zmienia_kolej_i_kolej_z_dowozem_ale_nie_droge_ani_intermodal(trakcja, sr, kont):
    sredni = M.oblicz_warianty(ZL, P, trakcja)
    kontener = M.oblicz_warianty(dict(ZL, ladunek_kolej=M.LADUNEK_KONTENER), P, trakcja)
    assert kontener["Kolejowy"]["co2_kg"] == pytest.approx(20 * 700 * P[kont])
    assert sredni["Kolejowy"]["co2_kg"] == pytest.approx(20 * 700 * P[sr])
    d = P["dowoz_km"]
    assert kontener["Kolej z dowozem"]["co2_kg"] == pytest.approx(20 * (d * P["co2_road"] + 700 * P[kont]) + 20 * P["co2_transship"])
    assert kontener["Drogowy"] == sredni["Drogowy"] and kontener["Intermodalny"] == sredni["Intermodalny"]
    assert kontener["Kolejowy"]["co2_kg"] < sredni["Kolejowy"]["co2_kg"]


def test_ladunek_domyslnie_sredni_i_bledne_wartosci():
    assert M.ladunek_kolej({}) == M.LADUNEK_SREDNI
    assert M.ladunek_kolej(dict(ladunek_kolej="")) == M.LADUNEK_SREDNI
    assert M.ladunek_kolej(dict(ladunek_kolej=float("nan"))) == M.LADUNEK_SREDNI
    with pytest.raises(ValueError, match="Nieznany rodzaj ładunku"):
        M.oblicz_warianty(dict(ZL, ladunek_kolej="Węgiel"), P, trakcja="elektryczna")


def test_csv_z_nowymi_kolumnami_i_bledem_z_numerem_wiersza():
    naglowek = "id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni,bocznica,klasa_pojazdu,ladunek_kolej\n"
    ok = naglowek + "1,A,B,700,2,10,,tak,Automatycznie z masy,Kontener\n2,A,B,700,2,10,,tak,,\n"
    wyn = M.przetworz_csv(M.wczytaj_csv(ok.encode("utf-8")), P, WAGI, trakcja="elektryczna")
    assert wyn.loc[0, "Drogowy_co2_kg"] == pytest.approx(2 * 700 * 0.335)
    assert wyn.loc[0, "Kolejowy_co2_kg"] == pytest.approx(2 * 700 * P["co2_rail_electric_kontener"])
    assert wyn.loc[1, "Kolejowy_co2_kg"] == pytest.approx(2 * 700 * P["co2_rail_electric"])
    zle = naglowek + "1,A,B,700,2,10,,tak,,Węgiel\n"
    with pytest.raises(ValueError, match="Wiersz 2: Nieznany rodzaj ładunku"):
        M.przetworz_csv(M.wczytaj_csv(zle.encode("utf-8")), P, WAGI, trakcja="elektryczna")


def test_raport_pokazuje_dobrana_klase_i_ladunek():
    from pypdf import PdfReader
    zl = dict(ZL, skad="A", dokad="B", masa_t=2, klasa_pojazdu=M.KLASA_AUTO, ladunek_kolej=M.LADUNEK_KONTENER)
    w = M.oblicz_warianty(zl, P, trakcja="elektryczna")
    pdf = raport_pdf(zl, w, M.ranking(w, WAGI), WAGI, "elektryczna", DF, parametry=P)
    tekst = " ".join(" ".join(p.extract_text().split()) for p in PdfReader(io.BytesIO(pdf)).pages)
    assert "dobrana z masy" in tekst and "Sztywna 3,5–7,5 t" in tekst and "Ładunek na kolei" in tekst and "Kontener" in tekst


def test_selektory_w_aplikacji():
    at = AppTest.from_file(APP, default_timeout=60).run()
    klasa = next(s for s in at.selectbox if s.label == "Klasa pojazdu drogowego")
    ladunek = next(s for s in at.selectbox if s.label == "Ładunek na kolei")
    assert klasa.value == M.KLASA_DOMYSLNA and ladunek.value == M.LADUNEK_SREDNI
    assert M.KLASA_AUTO in klasa.options
    klasa.set_value(M.KLASA_AUTO).run()
    assert not at.exception
    assert any("Dobrana klasa: Sztywna 26–32 t" in c.value for c in at.caption)   # masa domyślna 20 t
    next(s for s in at.selectbox if s.label == "Ładunek na kolei").set_value(M.LADUNEK_KONTENER).run()
    assert not at.exception
