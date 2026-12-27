import sys
import os
import subprocess
from pathlib import Path

import pandas as pd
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


def test_tryb_wszystkie_trakcje_wypisuje_kazda_trakcje(tmp_path, capsys, monkeypatch):
    p = plik(tmp_path, ["A-B,20,700,650,70000,10000"])
    monkeypatch.setattr(sys, "argv", ["porownaj.py", "--plik", str(p), "--trakcja", "wszystkie"])
    assert porownaj.main() == 0
    out = capsys.readouterr().out
    for t in M.TRAKCJE:
        assert f"Trakcja kolejowa: {t}" in out


def test_instrukcja_ecotransit_ma_aktualne_liczby_z_modelu():
    """Tabela w INSTRUKCJA_ECOTRANSIT.md jest punktem odniesienia: musi zgadzać się z modelem dla podanych kilometrów (nie może się zestarzeć po zmianie współczynników)."""
    import re
    tekst = (Path(__file__).parent.parent / "walidacja" / "INSTRUKCJA_ECOTRANSIT.md").read_text(encoding="utf-8")
    wiersze = re.findall(r"^\| ([^|]+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|$", tekst, re.M)
    assert len(wiersze) == 6
    trasy = [l.split(",")[0] for l in (Path(__file__).parent.parent / "walidacja" / "trasy_do_porownania.csv").read_text(encoding="utf-8").splitlines()[1:]]
    assert [w[0].replace(" – ", " - ") for w in wiersze] == trasy
    for _, d, k, drog, ue, pl, co2e, diesel in wiersze:
        zl = dict(km_drogowe=float(d), km_kolejowe=float(k), masa_t=20.0, objetosc_m3=0, termin_dni=None)
        oczek = [M.oblicz_warianty(zl, P, t) for t in ("elektryczna", "elektryczna (Polska)", "elektryczna (Polska, CO₂e)", "spalinowa")]
        assert int(drog) == pytest.approx(oczek[0]["Drogowy"]["co2_kg"], abs=1)
        assert [int(ue), int(pl), int(co2e), int(diesel)] == [pytest.approx(o["Kolejowy"]["co2_kg"], abs=1) for o in oczek]


@pytest.mark.parametrize("argumenty", [["--help"], ["--trakcja", "wszystkie"]])
def test_skrypt_dziala_w_konsoli_z_polska_strona_kodowa(argumenty, tmp_path):
    """Konsola i potoki Windows (cp1250) nie mają znaku ₂, a skrypt wypisuje CO₂e."""
    katalog = Path(__file__).parent.parent / "walidacja"
    arkusz = tmp_path / "trasy.csv"
    pd.read_csv(katalog / "trasy_do_porownania.csv").assign(
        km_drogowe=500, km_kolejowe=480, masa_t=20,
        ecotransit_drogowy_kg=900, ecotransit_kolejowy_kg=200).to_csv(arkusz, index=False)
    wynik = subprocess.run([sys.executable, str(katalog / "porownaj.py"), "--plik", str(arkusz), *argumenty],
                           capture_output=True, env=dict(os.environ, PYTHONIOENCODING="cp1250"), timeout=60)
    assert wynik.returncode == 0, (wynik.stdout + wynik.stderr).decode("utf-8", "replace")[-400:]
