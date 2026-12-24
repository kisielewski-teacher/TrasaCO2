"""Karta Projektu i scenariusz prezentacji: obietnice i nazwy z dokumentów muszą istnieć w aplikacji."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M

KORZEN = Path(__file__).parent.parent
KARTA = (KORZEN / "dokumentacja" / "karta_projektu.md").read_text(encoding="utf-8")
SCEN = (KORZEN / "dokumentacja" / "scenariusz_prezentacji.md").read_text(encoding="utf-8")
APP = (KORZEN / "app.py").read_text(encoding="utf-8")


def test_dokumenty_sa_oznaczone_jako_robocze_i_maja_pola_do_uzupelnienia():
    for t in (KARTA, SCEN):
        assert "Wersja robocza" in t or "wersja robocza" in t
        assert len(re.findall(r"\[[^\]]+\]", t)) >= 5


def test_nazwy_przyciskow_i_zakladek_z_dokumentow_istnieja_w_aplikacji():
    for nazwa in ("Pokaż przykład", "Pojedyncze zlecenie", "Źródła i walidacja", "Co to znaczy w praktyce", "Pobierz raport PDF",
                  "Oblicz odległości z mapy", "Dla komisji"):
        assert nazwa in APP, nazwa


def test_opis_wariantow_w_karcie_zgadza_sie_z_modelem():
    assert len(M.WARIANTY) == 7 and "siedmiu wariantów" in KARTA
    for nazwa in ("drogowy", "kolejowy", "kolej z dowozem", "intermodalny", "lotniczy", "wodny śródlądowy", "morski"):
        assert nazwa in KARTA.lower()


def test_scenariusz_miesci_sie_w_limicie_czasu_i_zostawia_zapas():
    # Wiersze planu minutowego "m:ss–m:ss": ostatnia część prezentacji kończy się nie później niż po 15 minutach.
    konce = [int(m.group(1)) * 60 + int(m.group(2)) for m in re.finditer(r"–(\d+):(\d\d) \|", SCEN)]
    assert konce and max(konce) <= 15 * 60 and max(konce) >= 10 * 60
    poczatki = [int(m.group(1)) * 60 + int(m.group(2)) for m in re.finditer(r"\| (\d+):(\d\d)–", SCEN)]
    assert poczatki[0] == 0 and all(a < b for a, b in zip(poczatki, poczatki[1:]))


DK = (KORZEN / "dokumentacja" / "dla_komisji.md").read_text(encoding="utf-8")


def _pokaz(trakcja=M.TRAKCJA_DOMYSLNA, **zmiany):
    """Warianty dla przykładu z przycisku „Pokaż przykład” (te same dane, które zobaczy komisja)."""
    P, _ = M.wczytaj_parametry()
    d = M.PRZYKLAD_POKAZOWY
    z = dict(km_drogowe=d["km"], km_kolejowe=d["km_rail"], masa_t=d["masa"], objetosc_m3=d["obj"], termin_dni=d["termin"],
             klasa_pojazdu=d["klasa"], bocznica_nadawca=d["b_nadawca"], bocznica_odbiorca=d["b_odbiorca"], km_lotnicze=d["km_lot"], **zmiany)
    return M.oblicz_warianty(z, P, trakcja)


def test_liczby_z_pokazu_w_scenariuszu_zgadzaja_sie_z_modelem():
    t = SCEN.replace("\u00a0", " ")
    pl = lambda x, m=0: M.liczba_pl(x, m).replace("\u00a0", " ")  # noqa: E731
    w = _pokaz()
    for wariant in ("Drogowy", "Kolejowy"):
        wiersz = f"| {wariant} | {pl(w[wariant]['co2_kg'])} | {pl(w[wariant]['koszt_pln'])} | {pl(w[wariant]['czas_dni'], 1)} |"
        assert wiersz in t, wiersz
    for trakcja in ("elektryczna", "spalinowa"):
        assert f"{pl(_pokaz(trakcja)['Kolejowy']['co2_kg'])} kg" in t, trakcja
    for paliwo in ("Elektryczny", "CNG", "LNG", "HVO"):
        assert f"{paliwo} {pl(_pokaz(paliwo_drogowe=paliwo)['Drogowy']['co2_kg'])} kg" in t, paliwo
    assert f"{pl(_pokaz(lotnisko=True)['Lotniczy']['co2_kg'])} kg" in t


def test_materialy_opisuja_domyslna_trakcje():
    assert "domyślnie (także w przykładzie) liczony jest polski miks" in DK
    assert "kolej elektryczna, polski miks" in SCEN and "Domyślnie jest średnia UE" not in SCEN


def test_materialy_wymieniaja_nowe_funkcje():
    for dokument in (DK, KARTA, SCEN):
        for slowo in ("e-TOLL", "561/2006", "HVO", "próg opłacalności"):
            assert slowo.lower() in dokument.lower(), slowo


def test_podsumowanie_dla_komisji_miesci_sie_na_jednej_stronie():
    import io
    from pypdf import PdfReader
    from trasaco2.report import markdown_do_pdf
    P, DF = M.wczytaj_parametry()
    tekst = M.podsumowanie_dla_komisji(KORZEN / "dokumentacja" / "dla_komisji.md", DF)
    assert len(PdfReader(io.BytesIO(markdown_do_pdf(tekst))).pages) == 1
