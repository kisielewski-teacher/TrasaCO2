"""Test na prawdziwych serwerach (Nominatim, OSRM, OpenRailRouting). Pomijany, chyba że ustawiono TRASACO2_SIEC=1.
Uruchomienie: set TRASACO2_SIEC=1 i python -m pytest testy/test_routing_na_zywo.py. Trwa ok. 20 s (limit 1 zapytanie/s Nominatim)."""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import routing as R

pytestmark = pytest.mark.skipif(os.environ.get("TRASACO2_SIEC") != "1", reason="test sieciowy: ustaw TRASACO2_SIEC=1")

# (skąd, dokąd, zakres km drogą, zakres km koleją): rzeczywiste odległości z dużym marginesem
TRASY = [("Słupsk", "Katowice", (600, 720), (560, 700)),
         ("Warszawa", "Berlin", (520, 640), (520, 640)),       # regresja: pierwsza stacja z Nominatim dawała 1736 km
         ("Hamburg", "Monachium", (700, 850), (700, 850))]    # polska nazwa miasta zagranicznego


@pytest.mark.parametrize("skad,dokad,droga,kolej", TRASY)
def test_trasy_na_zywo(skad, dokad, droga, kolej):
    d, k, ostrzezenie = R.odleglosci(skad, dokad)
    assert ostrzezenie is None
    assert droga[0] <= d <= droga[1]
    assert kolej[0] <= k <= kolej[1]
