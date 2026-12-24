"""Podręcznik ucznia: opisuje obecne funkcje, podaje liczby zgodne z modelem, a PDF odpowiada plikowi .md."""
import io
import re
import sys
from pathlib import Path

from pypdf import PdfReader

KORZEN = Path(__file__).parent.parent
sys.path.insert(0, str(KORZEN))
sys.path.insert(0, str(KORZEN / "dokumentacja"))
import zbuduj_podrecznik as Z  # noqa: E402
from trasaco2 import model as M  # noqa: E402

MD = (KORZEN / "dokumentacja" / "PODRECZNIK_UCZNIA.md").read_text(encoding="utf-8")
APP = (KORZEN / "app.py").read_text(encoding="utf-8")
P, _ = M.wczytaj_parametry()


def test_opisuje_obecne_funkcje():
    for slowo in ("CNG", "LNG", "HVO", "e-TOLL", "561/2006", "Pusty powrót", "próg opłacalności", "elektryczna (Polska, CO₂e)",
                  "Własne stawki", "Pełna tabela źródeł", "UŻYTKOWNIK"):
        assert slowo.lower() in MD.lower(), slowo


def test_wymienia_wszystkie_opcjonalne_kolumny_csv_z_aplikacji():
    for kolumna in ("paliwo_drogowe", "kierowcy", "norma_euro", "rok_etoll", "powrot_pojazdu", "dowoz_nadawca_km", "dowoz_odbiorca_km"):
        assert kolumna in APP and f"`{kolumna}`" in MD, kolumna


def test_liczby_z_rachunku_recznego_zgadzaja_sie_z_modelem():
    z = dict(km_drogowe=700, masa_t=20, objetosc_m3=40, termin_dni=3, bocznica_nadawca=True, bocznica_odbiorca=True)
    w = M.oblicz_warianty(z, P, M.TRAKCJA_DOMYSLNA)
    ue = M.oblicz_warianty(z, P, "elektryczna")
    for liczba in (w["Drogowy"]["co2_kg"], w["Kolejowy"]["co2_kg"], ue["Kolejowy"]["co2_kg"]):
        assert f"{M.liczba_pl(liczba)} kg".replace("\u00a0", " ") in MD.replace("\u00a0", " "), liczba
    wsp = f"{P[M.klucz_kolej(M.LADUNEK_SREDNI, M.TRAKCJA_DOMYSLNA)]:g}".replace(".", ",")
    assert f"× {wsp} =" in MD


def _tekst(pdf):
    t = " ".join(s.extract_text() for s in PdfReader(io.BytesIO(pdf)).pages)
    return re.sub(r"\s+", "", t)


def test_pdf_odpowiada_plikowi_md():
    zapisany = (KORZEN / "dokumentacja" / "PODRECZNIK_UCZNIA.pdf").read_bytes()
    assert _tekst(zapisany) == _tekst(Z.zbuduj(MD)), "uruchom: python dokumentacja/zbuduj_podrecznik.py"


def test_pdf_nie_pokazuje_znacznikow_markdown():
    t = " ".join(s.extract_text() for s in PdfReader(io.BytesIO(Z.zbuduj(MD))).pages)
    assert "**" not in t and "`" not in t and "| --- |" not in t and "## " not in t
