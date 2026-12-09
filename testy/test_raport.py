import io
import sys
from pathlib import Path

import pandas as pd
import pytest
from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M
from trasaco2.report import raport_pdf, raport_zbiorczy_pdf

P, DF = M.wczytaj_parametry()
WAGI = dict(co2=5, koszt=3, czas=2)


def tekst(pdf):
    return "\n".join(s.extract_text() for s in PdfReader(io.BytesIO(pdf)).pages)


def zlecenie(**kw):
    z = dict(skad="Słupsk", dokad="Katowice", km_drogowe=700.0, masa_t=20.0, objetosc_m3=40.0, termin_dni=3.0,
             bocznica_nadawca=True, bocznica_odbiorca=True)
    z.update(kw)
    return z


def _raport(z, klient="", **kw):
    w = M.oblicz_warianty(z, P)
    return raport_pdf(z, w, M.ranking(w, WAGI), WAGI, "elektryczna", DF, klient, None, P, **kw)


@pytest.mark.parametrize("klient", ["A & B", "<b>Firma</b>", "Zakład <script>x</script> & Co.", "Łódź „Test” ąęść"])
def test_znaki_specjalne_w_nazwie_klienta_nie_psuja_raportu(klient):
    t = tekst(_raport(zlecenie(), klient))
    assert "Klient:" in t and klient.split()[0].strip("<>") in t


def test_znaki_specjalne_w_nazwach_miast():
    t = tekst(_raport(zlecenie(skad="A&B <i>", dokad="C > D")))
    assert "A&B <i>" in t and "C > D" in t


def test_raport_pojedynczy_ma_estymacje_zrodla_i_oznacza_niedostepne_warianty():
    z = zlecenie(bocznica_nadawca=False, bocznica_odbiorca=False)
    t = tekst(_raport(z))
    assert "szacunkami" in t and "GLEC" in t
    assert "NIE (brak bocznicy)" in t and "Bocznice kolejowe" in t


def test_raport_pojedynczy_ma_ostrzezenie_przy_krotkiej_trasie():
    assert "Uwaga:" in tekst(_raport(zlecenie(km_drogowe=80.0)))
    assert "Uwaga:" not in tekst(_raport(zlecenie(km_drogowe=900.0)))


# --- raport zbiorczy ---
def _wyniki(n=3):
    df = pd.DataFrame([dict(id=i + 1, skad="Słupsk", dokad=f"Miasto {i}", km_drogowe=400 + 100 * i, masa_t=10 + i,
                            objetosc_m3=20, termin_dni=10, bocznica="tak") for i in range(n)])
    return M.przetworz_csv(df, P, WAGI)


def _zbiorczy(cel="Kolejowy", min_km=300.0, trasy=None, n=3, klient="", wyn=None):
    wyn = _wyniki(n) if wyn is None else wyn
    sc, ile = M.scenariusz(wyn, cel, min_km, trasy)
    return raport_zbiorczy_pdf(sc, ile, cel, min_km, trasy or [], "elektryczna", WAGI, DF, P, klient, wyn), sc, ile


def test_raport_zbiorczy_zawiera_zalozenia_podsumowanie_i_zlecenia():
    pdf, sc, ile = _zbiorczy()
    t = tekst(pdf)
    assert pdf.startswith(b"%PDF")
    assert "Raport zbiorczy" in t and "szacunkami" in t
    assert "Kolejowy" in t and f"Zmieniono {ile} z {len(sc)}" in t
    for kolumna in ("CO₂", "Koszt", "Czas"):
        assert kolumna in t
    assert "Miasto 0" in t and "Miasto 2" in t
    assert "GLEC" in t  # tabela źródeł


def test_raport_zbiorczy_podaje_poprawna_roznice_procentowa():
    pdf, sc, _ = _zbiorczy(cel="Kolejowy", min_km=0.0)
    ba, sk = sc["co2_baza"].sum(), sc["co2_scen"].sum()
    proc = (sk - ba) / ba * 100
    assert f"{proc:+.1f}%" in tekst(pdf)
    assert proc < 0  # kolej emituje mniej niż droga


def test_raport_zbiorczy_bez_zmian_nie_dzieli_przez_zero_i_mowi_o_tym():
    pdf, _, ile = _zbiorczy(min_km=99999.0)
    assert ile == 0 and "Zmieniono 0 z 3" in tekst(pdf)
    assert "+0.0%" in tekst(pdf) or "0.0%" in tekst(pdf)


def test_raport_zbiorczy_wiele_zlecen_i_znaki_specjalne():
    wyn = _wyniki(120)
    wyn.loc[0, "skad"] = "A & B <x>"
    pdf, sc, ile = _zbiorczy(wyn=wyn, klient="Firma & Syn <b>")
    r = PdfReader(io.BytesIO(pdf))
    assert len(r.pages) >= 3
    assert "A & B <x>" in tekst(pdf) and "Firma & Syn <b>" in tekst(pdf)


def test_raport_zbiorczy_wymienia_ostrzezenia_o_krotkich_trasach():
    df = pd.DataFrame([dict(id=1, skad="A", dokad="B", km_drogowe=60, masa_t=5, objetosc_m3=10, termin_dni=5, bocznica="tak"),
                       dict(id=2, skad="A", dokad="C", km_drogowe=900, masa_t=5, objetosc_m3=10, termin_dni=5, bocznica="tak")])
    wyn = M.przetworz_csv(df, P, WAGI)
    t = tekst(_zbiorczy(wyn=wyn, min_km=0.0)[0])
    assert "Ostrzeżenia" in t and "Trasa (60 km)" in t


def test_raport_zbiorczy_wybrane_trasy_trafiaja_do_zalozen():
    t = tekst(_zbiorczy(trasy=["Słupsk - Miasto 1"])[0])
    assert "Słupsk - Miasto 1" in t


def test_zastrzezenie_w_obu_raportach_i_ostrzezenie_o_przykladach():
    from pypdf import PdfReader
    import io
    P, DF = M.wczytaj_parametry()
    zl = dict(skad="A", dokad="B", km_drogowe=700, masa_t=20, objetosc_m3=40, termin_dni=3)
    w = M.oblicz_warianty(zl, P)
    wagi = {"co2": 1, "koszt": 1, "czas": 1}
    pdf = raport_pdf(zl, w, M.ranking(w, wagi), wagi, "elektryczna", DF, parametry=P)
    tekst = " ".join(" ".join(p.extract_text().split()) for p in PdfReader(io.BytesIO(pdf)).pages)
    assert "certyfikatu emisji" in tekst and "nie ponosi odpowiedzialności" in tekst
    assert "wartości przykładowych" in tekst
    # bez parametrów PRZYKŁAD ostrzeżenie znika
    df2 = DF[~DF["status"].str.upper().str.startswith("PRZYK")]
    pdf2 = raport_pdf(zl, w, M.ranking(w, wagi), wagi, "elektryczna", df2, parametry=P)
    tekst2 = " ".join(" ".join(p.extract_text().split()) for p in PdfReader(io.BytesIO(pdf2)).pages)
    assert "certyfikatu emisji" in tekst2 and "wartości przykładowych" not in tekst2


def test_teksty_w_tabeli_wariantow_mieszcza_sie_w_kolumnach():
    """Regresja: „NIE (brak drogi wodnej)” wystawało poza kolumnę „Dostępny” i nachodziło na sąsiednią."""
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from trasaco2 import report
    report._zarejestruj_fonty()
    szer = [32 * mm, 24 * mm, 22 * mm, 18 * mm, 42 * mm, 20 * mm, 20 * mm]
    teksty = [["Wariant", "CO₂ [kg CO₂e]", "Koszt [PLN]", "Czas [dni]", "Dostępny", "W terminie", "Ocena"],
              ["Wodny śródlądowy", "99999.9", "999999", "999.9", "NIE (" + max(report._BRAK.values(), key=len) + ")", "NIE", "0.00"],
              ["Kolej z dowozem", "99999.9", "999999", "999.9", "NIE (brak bocznicy)", "NIE", "-"]]
    for wiersz in teksty:
        for i, (t, s) in enumerate(zip(wiersz, szer)):
            font = "DejaVu-B" if wiersz is teksty[0] else "DejaVu"
            assert pdfmetrics.stringWidth(t, font, 8 if i != 0 or True else 9) <= s - 6, (t, s)
    assert sum(szer) <= 180 * mm
