"""README nie może się rozjechać z kodem: liczby i odnośniki do plików."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M

KORZEN = Path(__file__).parent.parent
README = (KORZEN / "README.md").read_text(encoding="utf-8")


def test_liczby_w_readme_zgadzaja_sie_z_modelem():
    assert len(M.WARIANTY) == 7 and "siedem wariantów" in README
    assert len(M.KLASY_POJAZDU) == 7 and "7 klas pojazdu" in README
    assert len(M.LADUNKI_KOLEJ) == 10 and "10 rodzajów ładunku kolejowego" in README
    assert len(M.TRAKCJE) == 4 and "cztery trakcje" in README


def test_odnosniki_i_sciezki_z_readme_istnieja():
    for cel in re.findall(r"\]\((?!https?://)([^)#]+)\)", README):  # tylko lokalne pliki
        assert (KORZEN / cel).exists(), cel
    for sciezka in re.findall(r"`((?:app\.py|testy|walidacja|trasaco2|dokumentacja)[^`\s]*)`", README):
        assert (KORZEN / sciezka.rstrip("/")).exists(), sciezka


def test_pliki_wymienione_jako_narzedzia_istnieja():
    for p in ("przyklad_zlecen.csv", "walidacja/porownaj.py", "testy/uruchom_testy.py", "trasaco2/data/parametry.csv"):
        assert (KORZEN / p).exists() and p in README, p
