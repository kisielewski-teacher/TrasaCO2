"""Trzecia karta wyniku ma coś mówić także wtedy, gdy rekomendowany jest transport drogowy (nie „0% mniej CO₂ niż drogowy”)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import styl  # noqa: E402


def w(**co2):
    return {n.replace("_", " "): dict(co2_kg=v, dostepny=True, na_czas=True) for n, v in co2.items()}


def test_inny_wariant_pokazuje_procent_wzgledem_drogi():
    h = styl.karty_wynikow("Kolejowy", w(Drogowy=1000, Kolejowy=200))
    assert "mniej CO₂e niż drogowy" in h and "80 procent" in h


def test_droga_pokazuje_ile_kg_wiecej_niz_najczystszy_dostepny_wariant():
    dane = w(Drogowy=1637, Kolejowy=275, Intermodalny=618, Morski=10, Lotniczy=5)
    dane["Morski"]["dostepny"] = False      # niedostępny nie może być punktem odniesienia
    dane["Lotniczy"]["na_czas"] = False     # poza terminem też nie
    h = styl.karty_wynikow("Drogowy", dane)
    assert "więcej CO₂e niż wariant „Kolejowy”" in h and "1\u00a0362 kg" in h
    assert "mniej CO₂e niż drogowy" not in h


def test_droga_bedaca_najczystsza_nie_pokazuje_zera_procent():
    h = styl.karty_wynikow("Drogowy", w(Drogowy=100, Intermodalny=300))
    trzecia = h.split('<div class="karta">')[3]
    assert "Najmniej CO₂e" in trzecia and "procent" not in trzecia and "kg" not in trzecia
