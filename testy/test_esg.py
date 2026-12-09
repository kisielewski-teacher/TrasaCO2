"""Szkic fragmentu raportu ESG (zakres 3, kategoria 4)."""
import re
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M
from trasaco2.report import szablon_esg_md

P, DF = M.wczytaj_parametry()
APP = str(Path(__file__).parent.parent / "app.py")
WAGI = {"co2": 1, "koszt": 1, "czas": 1}
CSV = Path(__file__).parent.parent / "przyklad_zlecen.csv"


def _dane(cel="Intermodalny"):
    wyn = M.przetworz_csv(M.wczytaj_csv(CSV.read_bytes()), P, WAGI)
    sc, ile = M.scenariusz(wyn, cel, 0.0, [])
    return wyn, sc


@pytest.mark.parametrize("cel", M.WARIANTY)
def test_szablon_zgodny_z_sumami_i_bez_nan(cel):
    wyn, sc = _dane(cel)
    md = szablon_esg_md(sc, wyn, "elektryczna", DF, "Firma Test")
    assert md.startswith("# Firma Test") and "zakresu 3, kategoria 4" in md
    assert "nan" not in md.lower() and "inf" not in md.lower()
    t = lambda kg: f"{kg / 1000:,.2f}".replace(",", " ").replace(".", ",")  # noqa: E731
    assert f"**{t(sc['co2_baza'].sum())} t CO₂e**" in md and f"**{t(sc['co2_scen'].sum())} t CO₂e**" in md
    wiersze = [l for l in md.splitlines() if re.match(r"\| (Drogowy|Kolejowy|Kolej z dowozem|Intermodalny|Lotniczy|Wodny śródlądowy) \|", l)]
    assert sum(int(l.split("|")[2]) for l in wiersze) == len(sc) == sum(int(l.split("|")[4]) for l in wiersze)


def test_puste_dane_i_brak_klienta_nie_wywalaja():
    wyn, sc = _dane()
    md = szablon_esg_md(sc.iloc[0:0], wyn.iloc[0:0], "elektryczna", DF)
    assert "[nazwa organizacji]" in md and "brak danych" in md and "nan" not in md.lower()


def test_szablon_nie_twierdzi_zgodnosci_iso_14083_i_ma_pola_do_uzupelnienia():
    wyn, sc = _dane()
    md = szablon_esg_md(sc, wyn, "elektryczna", DF)
    assert "zgodn" not in md.lower() and md.count("[") >= 6


def test_aplikacja_startuje_bez_wyjatku():
    assert not AppTest.from_file(APP, default_timeout=60).run().exception


def _docx(md):
    import io, zipfile
    from xml.dom import minidom
    from trasaco2.report import markdown_do_docx
    z = zipfile.ZipFile(io.BytesIO(markdown_do_docx(md)))
    assert z.testzip() is None
    for nazwa in z.namelist():
        minidom.parseString(z.read(nazwa))   # każdy plik jest poprawnym XML
    return z, z.read("word/document.xml").decode("utf-8")


def test_docx_ma_wymagane_czesci_tresc_i_tabele():
    wyn, sc = _dane()
    md = szablon_esg_md(sc, wyn, "elektryczna", DF, "Firma & <Test>")
    z, xml = _docx(md)
    assert {"[Content_Types].xml", "_rels/.rels", "word/document.xml"} <= set(z.namelist())
    assert "Firma &amp; &lt;Test&gt;" in xml and "zakresu 3, kategoria 4" in xml
    assert xml.count("<w:tr>") == sum(1 for l in md.splitlines() if l.startswith("|") and "---" not in l)
    assert "**" not in xml and "<w:b/>" in xml


def test_docx_odporny_na_znaki_sterujace_i_puste_dane():
    z, xml = _docx("# Tytuł\x00\x01\n\n- punkt ze \x07 znakiem\n\n| a | b |\n| --- | --- |\n| 1 | 2 |\n")
    assert "\x00" not in xml and "\x07" not in xml and "punkt ze  znakiem" in xml and xml.count("<w:tr>") == 2
    _docx("")


def test_przycisk_word_w_przegladarce_jest_sprawdzany():
    assert "szkic raportu ESG jako dokument Word" in (Path(__file__).parent.parent / "app.py").read_text(encoding="utf-8")
