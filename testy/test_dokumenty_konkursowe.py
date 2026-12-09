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
