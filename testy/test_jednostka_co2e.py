"""Wyniki emisji to CO₂e (tak liczy GLEC). Samo „CO₂” zostaje tylko tam, gdzie chodzi o sam gaz: wskaźnik KOBiZE,
pochłanianie przez drzewa i czynnik R-744. Wybór wskaźnika KOBiZE ma być w wynikach wyraźnie opisany."""
import io
import re
import sys
from pathlib import Path

import pytest
from pypdf import PdfReader
from streamlit.testing.v1 import AppTest

KORZEN = Path(__file__).parent.parent
sys.path.insert(0, str(KORZEN))
from trasaco2 import model as M, report as R  # noqa: E402

APP = str(KORZEN / "app.py")
PRAD_KOBIZE = next(k for k, v in M.PRADY.items() if v == "wsp_siec_pl")
PLIKI = ["app.py", "README.md", "trasaco2/model.py", "trasaco2/report.py", "trasaco2/styl.py",
         "walidacja/INSTRUKCJA_ECOTRANSIT.md"] + sorted(f"dokumentacja/{p.name}" for p in (KORZEN / "dokumentacja").glob("*.md"))
# Zwroty, w których chodzi o sam dwutlenek węgla, a nie o wynik w ekwiwalencie.
SAM_GAZ = re.compile(r"sam(?:o)? CO₂|tylko CO₂ ze spalania|\(CO₂ ze spalania|pochłanianie CO₂|10-40 kg CO₂|kg CO₂/MWh|R-744 \(CO₂\)|nie tylko CO₂|biogenicznego CO₂")
NOTA = "tylko CO₂ ze spalania"


@pytest.mark.parametrize("plik", PLIKI)
def test_wyniki_emisji_sa_opisane_jako_co2e(plik):
    zle = [f"{nr}: {linia.strip()[:120]}" for nr, linia in enumerate((KORZEN / plik).read_text(encoding="utf-8").splitlines(), 1)
           if re.search("CO₂(?!e)", SAM_GAZ.sub("", linia))]
    assert not zle, "\n".join(zle)


def test_csv_ze_stara_nazwa_pominiecia_czynnika_nadal_dziala():
    assert M.czynnik_chlodniczy({"czynnik_chlodniczy": "Pomiń (tylko +12% CO₂)"}) == M.CZYNNIK_POMIN


def przyklad():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button(key="pokaz_przyklad").click().run()
    return at


def podpisy(at):
    return " ".join(c.value for c in at.caption)


def test_bez_wskaznika_kobize_nie_ma_uwagi():
    assert NOTA not in podpisy(przyklad())


def test_trakcja_kobize_ma_uwage_w_aplikacji():
    at = przyklad()
    next(r for r in at.radio if r.label == "Trakcja kolejowa").set_value("elektryczna (Polska)").run()
    assert not at.exception and NOTA in podpisy(at)


def test_prad_kobize_ma_uwage_w_aplikacji():
    at = przyklad()
    at.selectbox(key="paliwo").set_value("Elektryczny").run()
    at.selectbox(key="prad").set_value(PRAD_KOBIZE).run()
    assert not at.exception and NOTA in podpisy(at)


def pdf(trakcja, **zmiany):
    P, df = M.wczytaj_parametry()
    zl = dict(skad="A", dokad="B", km_drogowe=550, masa_t=24, objetosc_m3=60, termin_dni=5, bocznica_nadawca=True, bocznica_odbiorca=True, **zmiany)
    wagi = {"co2": 5, "koszt": 3, "czas": 2}
    w = M.oblicz_warianty(zl, P, trakcja)
    dane = R.raport_pdf(zl, w, M.ranking(w, wagi), wagi, trakcja, df, "Klient", None, P)
    return " ".join("".join(s.extract_text() for s in PdfReader(io.BytesIO(dane)).pages).split())


def test_uwaga_o_kobize_w_raporcie_tylko_gdy_uzyty():
    uwaga = "obejmuje tylko CO₂ ze spalania, więc emisje z prądu"
    assert uwaga not in pdf(M.TRAKCJA_DOMYSLNA)
    assert uwaga in pdf("elektryczna (Polska)")
    assert uwaga in pdf(M.TRAKCJA_DOMYSLNA, paliwo_drogowe="Elektryczny", prad_ladowania=PRAD_KOBIZE)
