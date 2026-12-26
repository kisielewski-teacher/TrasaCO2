"""Tabela „Źródła” (aplikacja i PDF) jest czytana przez ludzi: bez nazw zmiennych z kodu, roboczych skrótów i kropek dziesiętnych.
Kolumna „klucz” to identyfikator i jej to nie dotyczy."""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M  # noqa: E402

_, DF = M.wczytaj_parametry()
KOLUMNY = ["opis", "zrodlo", "zalozenia", "status"]
# Adresy i nazwy plików źródłowych oraz numery wersji mogą mieć kropki i podkreślenia.
TECHNICZNE = re.compile(r"\S*(?:\.pdf|\.gov|\.eu|\.pl/|\.com|_en\b)\S*|\bv\d+\.\d+")
ZMIENNA = re.compile(r"\b[a-z0-9]+(?:_[a-z0-9]+)+\b")
ROBOCZE = re.compile(r"z notatek|renderu|drop-in|\(wyszukiwanie\)|parametr użytkownika", re.I)
KROPKA = re.compile(r"(?<![\w.])\d+\.\d+(?![\w.])")


@pytest.mark.parametrize("kolumna", KOLUMNY)
@pytest.mark.parametrize("wzorzec", [ZMIENNA, ROBOCZE, KROPKA], ids=["nazwy_zmiennych", "robocze_zwroty", "kropka_dziesietna"])
def test_opisy_sa_napisane_dla_czytelnika(kolumna, wzorzec):
    zle = {f"{klucz}: {m[0]}" for klucz, tekst in zip(DF["klucz"], DF[kolumna].astype(str)) for m in [wzorzec.search(TECHNICZNE.sub("", tekst))] if m}
    assert not zle, "\n".join(sorted(zle)[:15])
