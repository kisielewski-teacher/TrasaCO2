"""Projekty polityki prywatności i regulaminu: zgodność opisu z faktycznym działaniem aplikacji."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import routing

KORZEN = Path(__file__).parent.parent
PP = (KORZEN / "dokumentacja" / "polityka_prywatnosci.md").read_text(encoding="utf-8")
RG = (KORZEN / "dokumentacja" / "regulamin.md").read_text(encoding="utf-8")


def test_oba_dokumenty_sa_oznaczone_jako_projekt_i_maja_pola_do_uzupelnienia():
    for t in (PP, RG):
        assert "Projekt roboczy" in t and "prawnik" in t.lower() and len(re.findall(r"\[[^\]]+\]", t)) >= 3


def test_polityka_wymienia_wszystkie_uslugi_zewnetrzne_z_routingu():
    zrodlo = (KORZEN / "trasaco2" / "routing.py").read_text(encoding="utf-8")
    for nazwa, fragment in (("Nominatim", "nominatim"), ("OSRM", "osrm"), ("OpenRailRouting", "openrailrouting")):
        assert fragment in zrodlo.lower() and nazwa in PP, nazwa


def test_aplikacja_nie_zapisuje_danych_na_dysk_ani_do_bazy():
    # Polityka twierdzi, że dane z formularza i CSV nie są zapisywane: kod aplikacji nie może pisać do plików ani baz.
    for plik in [KORZEN / "app.py", *(KORZEN / "trasaco2").glob("*.py")]:
        kod = plik.read_text(encoding="utf-8")
        assert not re.search(r"open\([^)]*['\"][wax]b?['\"]|write_text|write_bytes|sqlite3|\.to_sql|\.to_csv\(['\"]", kod), plik.name


def test_polityka_nie_obiecuje_wyslania_wagi_ani_klienta_do_map():
    kod = (KORZEN / "trasaco2" / "routing.py").read_text(encoding="utf-8")
    assert "masa" not in kod.lower() and "klient" not in kod.lower()
    assert "Nie wysyłamy" in PP and routing.NOMINATIM.startswith("https://")
