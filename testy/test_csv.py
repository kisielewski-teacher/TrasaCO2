"""Import CSV z uszkodzonymi i nietypowymi danymi (np. plik z polskiego Excela: cp1250, średniki, przecinek dziesiętny)."""
import io
import math
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M

P, _ = M.wczytaj_parametry()
W = dict(co2=1, koszt=1, czas=1)
H = "id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni\n"


def wczytaj(tekst, kodowanie="utf-8"):
    return M.przetworz_csv(M.wczytaj_csv(tekst.encode(kodowanie) if isinstance(tekst, str) else tekst), P, W)


def bez_nan(df):
    liczby = df.select_dtypes("number")
    return not liczby.isna().any().any() and not liczby.isin([math.inf, -math.inf]).any().any()


# --- kodowanie i separatory ---
def test_poprawny_plik():
    w = wczytaj(H + "1,Słupsk,Łódź,500,10,20,5\n")
    assert len(w) == 1 and bez_nan(w) and w.loc[0, "skad"] == "Słupsk"


def test_utf8_z_bom():
    assert len(wczytaj(b"\xef\xbb\xbf" + (H + "1,A,B,500,10,20,5\n").encode())) == 1


def test_cp1250_z_polskimi_znakami_z_excela():
    w = wczytaj((H + "1,Słupsk,Łódź,500,10,20,5\n").encode("cp1250"))
    assert w.loc[0, "skad"] == "Słupsk" and w.loc[0, "dokad"] == "Łódź"


def test_srednik_i_przecinek_dziesietny_jak_w_polskim_excelu():
    w = wczytaj((H.replace(",", ";") + "1;Słupsk;Łódź;500,5;10,25;20;5\n").encode("cp1250"))
    assert w.loc[0, "km_drogowe"] == pytest.approx(500.5) and w.loc[0, "masa_t"] == pytest.approx(10.25)


def test_tabulator_jako_separator():
    assert len(wczytaj(H.replace(",", "\t") + "1\tA\tB\t500\t10\t20\t5\n")) == 1


def test_naglowki_ze_spacjami_i_wielkimi_literami():
    w = wczytaj("ID, Skad ,Dokad,KM_DROGOWE,Masa_t,Objetosc_m3,Termin_dni\n1,A,B,500,10,20,5\n")
    assert len(w) == 1 and bez_nan(w)


def test_cudzyslowy_i_przecinek_w_polu_tekstowym():
    w = wczytaj(H + '1,"Gdańsk, Port",B,500,10,20,5\n')
    assert w.loc[0, "skad"] == "Gdańsk, Port"


def test_zera_wiodace_w_id_zostaja():
    assert wczytaj(H + "007,A,B,500,10,20,5\n").loc[0, "id"] == "007"


# --- pliki, które nie są poprawnym CSV ---
@pytest.mark.parametrize("dane,fragment", [
    (b"", "pusty"), (b"   \n\n  ", "pusty"), (H.encode(), "żadnych zleceń"),
    (bytes(range(256)) * 20, "binarne"), (b"\x00\x01\x02garbage\x00", "binarne")])
def test_niepoprawne_pliki_daja_czytelny_blad_po_polsku(dane, fragment):
    with pytest.raises(ValueError, match=fragment):
        M.wczytaj_csv(dane)


def test_za_duzo_wierszy():
    dane = H + "".join(f"{i},A,B,500,10,20,5\n" for i in range(M.MAKS_WIERSZY + 1))
    with pytest.raises(ValueError, match="wierszy"):
        M.wczytaj_csv(dane.encode())


def test_za_duzy_plik():
    with pytest.raises(ValueError, match="za duży"):
        M.wczytaj_csv(b"x" * (M.MAKS_BAJTOW + 1))


# --- błędne wartości ---
@pytest.mark.parametrize("wiersz,fragment", [
    ("1,A,B,abc,10,20,5", "km_drogowe"), ("1,A,B,-5,10,20,5", "km_drogowe"), ("1,A,B,0,10,20,5", "km_drogowe"),
    ("1,A,B,,10,20,5", "km_drogowe"), ("1,A,B,inf,10,20,5", "km_drogowe"), ("1,A,B,nan,10,20,5", "km_drogowe"),
    ("1,A,B,1e12,10,20,5", "km_drogowe"), ("1,A,B,500,0,20,5", "masa_t"), ("1,A,B,500,,20,5", "masa_t"),
    ("1,A,B,500,-1,20,5", "masa_t"), ("1,A,B,500,1e9,20,5", "masa_t"), ("1,A,B,500,10,-20,5", "objetosc_m3"),
    ("1,A,B,500,10,xyz,5", "objetosc_m3"), ("1,A,B,500,10,20,-3", "termin_dni"), ("1,A,B,500,10,20,jutro", "termin_dni"),
    ("1,A,B,500,10,20,9999", "termin_dni")])
def test_bledne_wartosci_wskazuja_wiersz_kolumne_i_nie_daja_nan(wiersz, fragment):
    with pytest.raises(ValueError) as e:
        wczytaj(H + wiersz + "\n")
    tekst = str(e.value)
    assert "Wiersz 2" in tekst and fragment in tekst
    assert "could not convert" not in tekst and "float" not in tekst  # bez angielskich komunikatów Pythona


def test_wiele_bledow_naraz_jest_listowane_a_nie_tylko_pierwszy():
    with pytest.raises(ValueError) as e:
        wczytaj(H + "1,A,B,abc,10,20,5\n2,A,B,500,-1,20,5\n3,A,B,500,10,20,5\n")
    t = str(e.value)
    assert "Wiersz 2" in t and "Wiersz 3" in t and "Wiersz 4" not in t


def test_lista_bledow_jest_ograniczona():
    with pytest.raises(ValueError) as e:
        wczytaj(H + "".join(f"{i},A,B,abc,10,20,5\n" for i in range(50)))
    assert str(e.value).count("Wiersz") <= 11 and "więcej" in str(e.value)


def test_powtorzone_id_to_blad():
    with pytest.raises(ValueError, match="id"):
        wczytaj(H + "1,A,B,500,10,20,5\n1,C,D,500,10,20,5\n")


def test_puste_pola_opcjonalne_sa_ok_i_termin_zero_oznacza_brak():
    w = wczytaj(H + "1,A,B,500,10,,\n2,A,B,500,10,20,0\n")
    assert bez_nan(w) and w["Drogowy_na_czas"].all() and w["Kolejowy_na_czas"].all()


def test_brakujace_kolumny_wymienia_wszystkie():
    with pytest.raises(ValueError, match="masa_t.*termin_dni|termin_dni.*masa_t"):
        M.przetworz_csv(M.wczytaj_csv(b"id,skad,dokad,km_drogowe,objetosc_m3\n1,A,B,500,20\n"), P, W)


def test_nazwy_z_tagami_html_zostaja_tekstem():
    w = wczytaj(H + '1,"<img src=x onerror=alert(1)>",B,500,10,20,5\n')
    assert w.loc[0, "skad"] == "<img src=x onerror=alert(1)>"


# --- eksport: wstrzyknięcie formuł do Excela ---
@pytest.mark.parametrize("zlosliwe", ["=HYPERLINK(\"http://x\")", "+cmd|' /C calc'!A0", "-2+3", "@SUM(A1)", "\t=1", "\r=1"])
def test_eksport_csv_neutralizuje_formuly(zlosliwe):
    df = pd.DataFrame({"trasa": [zlosliwe, "Gdańsk - Łódź"], "co2": [1.0, -2.5]})
    wroc = pd.read_csv(io.BytesIO(M.bezpieczny_csv(df)), dtype=str, encoding="utf-8-sig", keep_default_na=False)
    assert wroc.loc[0, "trasa"] == "'" + zlosliwe          # komórka nie zaczyna się już od znaku formuły
    assert wroc.loc[0, "co2"] == "1.0" and wroc.loc[1, "co2"] == "-2.5"  # liczby (także ujemne) bez zmian
    assert wroc.loc[1, "trasa"] == "Gdańsk - Łódź"


def test_eksport_csv_ma_bom_dla_excela():
    assert M.bezpieczny_csv(pd.DataFrame({"a": ["ą"]})).startswith(b"\xef\xbb\xbf")



TEKST_CSV = "id,skad,dokad,km_drogowe,masa_t,objetosc_m3,termin_dni\n1,Łódź,Gdańsk,300,10,20,3\n"


@pytest.mark.parametrize("kodowanie", ["utf-16", "utf-16-le", "utf-16-be"])
def test_csv_utf16_z_bom_z_excela(kodowanie):
    """Excel „Tekst Unicode” zapisuje UTF-16 z BOM i tabulatorami."""
    bom = {"utf-16": b"", "utf-16-le": b"\xff\xfe", "utf-16-be": b"\xfe\xff"}[kodowanie]
    df = M.wczytaj_csv(bom + TEKST_CSV.replace(",", "\t").encode(kodowanie))
    assert df.loc[0, "skad"] == "Łódź" and df.loc[0, "km_drogowe"] == "300"


def test_csv_utf16_bez_bom_nadal_odrzucany_jako_binarny():
    with pytest.raises(ValueError, match="binarne"):
        M.wczytaj_csv(TEKST_CSV.encode("utf-16-le"))
