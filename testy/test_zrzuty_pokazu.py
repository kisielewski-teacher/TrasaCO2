"""Skrypt zrzutów „planu B” klika w napisy, które muszą istnieć w aplikacji, a jego wynik nie trafia do repozytorium."""
import re
from pathlib import Path

KORZEN = Path(__file__).parent.parent
JS = (KORZEN / "dokumentacja" / "zrzuty_pokazu.js").read_text(encoding="utf-8")
APP = (KORZEN / "app.py").read_text(encoding="utf-8")


def test_napisy_klikane_przez_skrypt_sa_w_aplikacji():
    napisy = re.findall(r"(?:przycisk|pole|sekcja)\('([^']+)'\)", JS)
    assert len(napisy) >= 5
    for napis in napisy:
        assert napis in APP, napis


def test_zrzuty_sa_ignorowane_przez_git():
    assert "zrzuty_pokazu/" in (KORZEN / ".gitignore").read_text(encoding="utf-8").split()
