"""To, co komisja widzi na ekranie: baner zgodny z zakresem aplikacji, czytelne duże liczby, próg opłacalności po ludzku
i wyróżniony słupek rekomendacji."""
import json
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import styl  # noqa: E402

APP = str(Path(__file__).parent.parent / "app.py")


@pytest.mark.parametrize("srodek", ["samochodowy", "kolejowy", "intermodalny", "lotniczy", "wodny"])
def test_baner_wymienia_wszystkie_rodzaje_transportu(srodek):
    assert srodek in styl.BANER


def test_liczby_od_10_tysiecy_maja_odstep_tysiecy():
    h = styl.karty_samochodu(dict(co2_kg=15898.2, koszt_pln=31083.0, czas_dni=1.0))
    assert "15\u00a0898" in h and "31\u00a0083" in h
    assert "--cel:15898" not in h      # licznik CSS nie umie grupować cyfr


def test_mniejsze_liczby_nadal_maja_licznik():
    h = styl.karty_samochodu(dict(co2_kg=1637.0, koszt_pln=3649.0, czas_dni=0.4))
    assert "--cel:1637" in h and "--cel:3649" in h


def aplikacja():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button(key="pokaz_przyklad").click().run()
    assert not at.exception
    return at


def test_prog_oplacalnosci_bez_technicznych_sformulowan():
    ex = next(e for e in aplikacja().expander if e.label.startswith("Próg opłacalności kolei"))
    tekst = " ".join(m.value for m in ex.markdown)
    assert "na każdej trasie" in tekst and "na żadnej (do 20\u00a0000 km)" in tekst
    assert "od 1 km" not in tekst and "nigdy" not in tekst


def test_wykres_wyroznia_rekomendowany_wariant():
    at = aplikacja()
    spec = json.loads(at.get("vega_lite_chart")[0].proto.spec)
    kolor = spec["layer"][0]["encoding"]["color"]
    assert "Kolejowy" in json.dumps(kolor, ensure_ascii=False)
    assert kolor["condition"]["value"] == "#b45309" and kolor["value"] == "#14b8a6"
    assert any("Pomarańczowy słupek" in c.value and "Kolejowy" in c.value for c in at.caption)
