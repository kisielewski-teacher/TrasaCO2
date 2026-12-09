import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "walidacja"))
from trasaco2 import model as M
import porownaj

P, _ = M.wczytaj_parametry()
NAGLOWEK = "trasa,masa_t,km_drogowe,km_kolejowe,ecotransit_drogowy_kg,ecotransit_kolejowy_kg\n"


def plik(tmp_path, wiersze):
    p = tmp_path / "t.csv"
    p.write_text(NAGLOWEK + "\n".join(wiersze) + "\n", encoding="utf-8")
    return p


def test_odchylenie_wzgledem_ecotransit(tmp_path):
    ref_drog = 20 * 700 * P["co2_road"] * 1.10   # EcoTransIT o 10% wyżej niż my
    ref_kol = 20 * 650 * P["co2_rail_electric"] * 0.80
    w = porownaj.porownaj(plik(tmp_path, [f"A-B,20,700,650,{ref_drog},{ref_kol}"]), P, "elektryczna")
    assert w[0]["odchylenie_drogowy_proc"] == pytest.approx(-100 / 11, abs=0.01)  # (x - 1.1x) / 1.1x
    assert w[0]["odchylenie_kolejowy_proc"] == pytest.approx(25.0, abs=0.01)      # (x - 0.8x) / 0.8x


def test_puste_wyniki_ecotransit_to_brak_odchylenia_a_nie_blad(tmp_path):
    w = porownaj.porownaj(plik(tmp_path, ["A-B,20,700,,,"]), P, "elektryczna")
    assert w[0]["odchylenie_drogowy_proc"] is None and w[0]["odchylenie_kolejowy_proc"] is None
    assert w[0]["nasz_drogowy_kg"] == pytest.approx(20 * 700 * P["co2_road"])
    assert w[0]["nasz_kolejowy_kg"] == pytest.approx(20 * 700 * P["co2_rail_electric"])  # brak km kolejowych: jak drogowe


def test_brak_odleglosci_to_czytelny_blad(tmp_path):
    with pytest.raises(ValueError, match="km_drogowe"):
        porownaj.porownaj(plik(tmp_path, ["A-B,20,,,,"]), P, "elektryczna")


def test_podsumowanie_srednia_bezwzgledna_i_ocena(tmp_path):
    d = 20 * 700 * P["co2_road"]
    w = porownaj.porownaj(plik(tmp_path, [f"A,20,700,,{d * 1.1},", f"B,20,700,,{d * 0.9},"]), P, "elektryczna")
    s = porownaj.podsumuj(w)
    assert s["drogowy"]["liczba"] == 2 and s["drogowy"]["srednia_bezwzgledna_proc"] == pytest.approx(10.0, abs=1.5)
    assert s["kolejowy"]["liczba"] == 0


def test_dolaczony_arkusz_ma_co_najmniej_piec_tras_i_puste_wyniki():
    import csv
    wiersze = list(csv.DictReader(open(Path(__file__).parent.parent / "walidacja" / "trasy_do_porownania.csv", encoding="utf-8")))
    assert len(wiersze) >= 5
    assert all(w["ecotransit_drogowy_kg"] == "" and w["ecotransit_kolejowy_kg"] == "" for w in wiersze)
