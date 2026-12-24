"""Przycisk „Pokaż przykład” i podsumowanie dla komisji."""
import io
import re
import sys
import zipfile
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M
from trasaco2.report import markdown_do_docx, markdown_do_pdf

P, DF = M.wczytaj_parametry()
APP = str(Path(__file__).parent.parent / "app.py")
MD = Path(__file__).parent.parent / "dokumentacja" / "dla_komisji.md"
WAGI = {"co2": 5, "koszt": 3, "czas": 2}


def _przycisk(at):
    return next(b for b in at.button if b.label == "Pokaż przykład")


def test_przyklad_pokazowy_jest_poprawnym_zleceniem_ze_wszystkimi_kluczami_widgetow():
    X = M.PRZYKLAD_POKAZOWY
    assert X["klasa"] in M.KLASY_DOSTEPNE and X["ladunek"] in M.LADUNKI_KOLEJ and X["typ_statku"] in M.STATKI
    w = M.oblicz_warianty(dict(km_drogowe=X["km"], km_kolejowe=X["km_rail"], km_lotnicze=X["km_lot"], masa_t=X["masa"], objetosc_m3=X["obj"],
                               termin_dni=X["termin"], klasa_pojazdu=X["klasa"], bocznica_nadawca=X["b_nadawca"], bocznica_odbiorca=X["b_odbiorca"],
                               lotnisko=X["lotnisko"]), P, trakcja="elektryczna")
    assert M.najlepszy(w, WAGI) == "Kolejowy"   # przykład pokazuje wygraną kolei przy domyślnych wagach
    o = M.ranking(w, WAGI)
    # przykład ma pokazywać różnice: kilka dostępnych wariantów, część niedostępna, rekomendacja istnieje
    assert sum(v is not None for v in o.values()) >= 3 and any(v is None for v in o.values()) and M.najlepszy(w, WAGI)


def test_przycisk_wypelnia_formularz_bez_sieci_i_bez_ostrzezen():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not _przycisk(at).value
    _przycisk(at).click().run()
    assert not at.exception
    assert not any("Session State" in w.value for w in at.warning)
    X = M.PRZYKLAD_POKAZOWY
    assert at.text_input(key="skad").value == "Gdańsk" and at.text_input(key="dokad").value == "Wrocław"
    assert at.number_input(key="km").value == X["km"] and at.number_input(key="km_rail").value == X["km_rail"]
    assert at.number_input(key="masa").value == 24.0 and at.checkbox(key="b_nadawca").value and at.checkbox(key="b_odbiorca").value and not at.checkbox(key="lotnisko").value
    d = at.dataframe[0].value["Dostępny"]
    assert d["Kolejowy"] and d["Drogowy"] and d["Intermodalny"] and not d["Lotniczy"] and not d["Wodny śródlądowy"] and not d["Morski"]
    assert "Kolejowy" in " ".join(m.value for m in at.markdown)   # karta rekomendacji


def test_przycisk_mozna_klikac_wielokrotnie_i_reczna_zmiana_po_nim_dziala():
    at = AppTest.from_file(APP, default_timeout=60).run()
    _przycisk(at).click().run()
    at.number_input(key="masa").set_value(30.0).run()
    assert not at.exception and at.number_input(key="masa").value == 30.0
    _przycisk(at).click().run()
    assert at.number_input(key="masa").value == 24.0 and not at.exception


def test_podsumowanie_ma_podstawione_liczby_z_modelu():
    t = M.podsumowanie_dla_komisji(MD, DF)
    assert "{{" not in t
    assert f"dla {len(M.WARIANTY)} wariantów" in t and f"{len(DF)} parametrów" in t
    zw = int(DF["status"].astype(str).str.startswith("ZWERYFIKOWANO").sum())
    assert f"{zw} z nich jest zweryfikowanych" in t


def test_twierdzenia_podsumowania_pokrywaja_sie_z_aplikacja():
    t = M.podsumowanie_dla_komisji(MD, DF).lower()
    for slowo in ("pokaż przykład", "glec", "kobize", "pdf", "esg", "csv", "przykład", "ecotransit"):
        assert slowo in t, slowo
    app = Path(APP).read_text(encoding="utf-8")
    for obietnica in ("Pokaż przykład", "Pobierz raport PDF", "Pojedyncze zlecenie", "Import CSV i scenariusz", "Źródła i walidacja"):
        assert obietnica in app, obietnica


def test_pdf_i_word_z_podsumowania():
    from pypdf import PdfReader
    t = M.podsumowanie_dla_komisji(MD, DF)
    pdf = markdown_do_pdf(t)
    tekst = " ".join(" ".join(p.extract_text().split()) for p in PdfReader(io.BytesIO(pdf)).pages)
    assert pdf[:4] == b"%PDF" and "Problem" in tekst and "Ograniczenia" in tekst and "**" not in tekst
    z = zipfile.ZipFile(io.BytesIO(markdown_do_docx(t)))
    assert z.testzip() is None and "Rozwiązanie" in z.read("word/document.xml").decode("utf-8")


def test_pdf_odporny_na_html_i_znaki_specjalne():
    from pypdf import PdfReader
    pdf = markdown_do_pdf("# T <b>\n\n- punkt <script>x</script> & **gruby**\n1. lista\n")
    tekst = " ".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)
    assert "<script>x</script>" in tekst and "gruby" in tekst   # znaczniki wypisane jako zwykły tekst, nie zinterpretowane
    markdown_do_pdf("")


def test_zakladka_w_aplikacji_i_przyciski():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert [t.label for t in at.tabs][-1] == "Dla komisji"
    assert any(re.search("Problem", m.value) for m in at.markdown) and not at.exception


def test_wykres_pokazuje_tylko_dostepne_warianty_a_podpis_wymienia_pozostale():
    at = AppTest.from_file(APP, default_timeout=60).run()
    _przycisk(at).click().run()
    assert not at.exception
    podpisy = " ".join(c.value for c in at.caption)
    assert "Wykres pokazuje tylko dostępne warianty" in podpisy and "Lotniczy" in podpisy
    for pole in ("lotnisko", "droga_wodna", "port_morski", "b_nadawca"):
        at.checkbox(key=pole).set_value(True)
    at.run()
    assert not at.exception
    d = at.dataframe[0].value["Dostępny"]
    assert d["Lotniczy"] and d["Wodny śródlądowy"] and d["Morski"]
    assert "Kolej z dowozem" not in " ".join(c.value for c in at.caption if "Wykres pokazuje" in c.value) or not d["Kolej z dowozem"]


# --- ocena w skali logarytmicznej (odporna na skrajne warianty) ---
def _przyklad(**dod):
    X = M.PRZYKLAD_POKAZOWY
    return M.oblicz_warianty(dict(km_drogowe=X["km"], km_kolejowe=X["km_rail"], km_lotnicze=X["km_lot"], masa_t=X["masa"], objetosc_m3=X["obj"],
                                  termin_dni=X["termin"], bocznica_nadawca=True, bocznica_odbiorca=True, **dod), P, trakcja="elektryczna")


def test_lot_nie_zmienia_rekomendacji_ani_nie_ukrywa_roznicy_miedzy_koleja_a_droga():
    bez, z = M.ranking(_przyklad(), WAGI), M.ranking(_przyklad(lotnisko=True), WAGI)
    assert M.najlepszy(_przyklad(), WAGI) == M.najlepszy(_przyklad(lotnisko=True), WAGI) == "Kolejowy"
    assert z["Drogowy"] - z["Kolejowy"] > 0.1           # wcześniej (liniowo) różnica wynosiła 0,01
    assert z["Lotniczy"] == max(v for v in z.values() if v is not None)


@pytest.mark.parametrize("wagi", [dict(co2=1, koszt=0, czas=0), dict(co2=0, koszt=1, czas=0), dict(co2=0, koszt=0, czas=1), WAGI, dict(co2=10, koszt=10, czas=10)])
def test_wlasnosci_oceny_zakres_dominacja_i_skala(wagi):
    w = _przyklad(lotnisko=True, droga_wodna=True, port_morski=True)
    o = M.ranking(w, wagi)
    ok = {n: v for n, v in o.items() if v is not None}
    assert all(0.0 <= v <= 1.0 for v in ok.values()) and all(v == v for v in ok.values())
    mn = {k: min(w[n][p] for n in ok) for k, p in (("co2", "co2_kg"), ("koszt", "koszt_pln"), ("czas", "czas_dni"))}
    pelna = {k: v * 7 for k, v in wagi.items()}            # skalowanie wszystkich wag nie zmienia ocen
    assert M.ranking(w, pelna) == pytest.approx(o)
    if wagi["co2"] and not wagi["koszt"] and not wagi["czas"]:
        assert min(ok, key=ok.get) == min(ok, key=lambda n: w[n]["co2_kg"])   # sama waga CO2: wygrywa najniższa emisja
    assert mn["co2"] > 0


def test_ocena_jest_niezalezna_od_jednostek_i_monotoniczna():
    w = _przyklad(lotnisko=True)
    o = M.ranking(w, WAGI)
    w2 = {n: dict(v, koszt_pln=v["koszt_pln"] * 1000) for n, v in w.items()}   # zmiana jednostki kosztu (PLN -> mPLN)
    assert M.ranking(w2, WAGI) == pytest.approx(o)
    ok = [n for n, v in o.items() if v is not None]
    por = sorted(ok, key=lambda n: w[n]["co2_kg"])
    o1 = M.ranking(w, dict(co2=1, koszt=0, czas=0))
    assert [o1[n] for n in por] == sorted(o1[n] for n in por)                  # więcej CO2 = gorsza ocena


def test_naglowek_nie_zostaje_sam_na_koncu_strony_pdf():
    """Regresja: nagłówek „Źródła” lądował na dole strony 1, a jego treść na stronie 2 (odstęp po nagłówku łamał keepWithNext)."""
    from pypdf import PdfReader
    for ile in range(0, 40):   # różne długości treści przesuwają miejsce łamania strony
        md = "# T\n\n" + "\n".join(f"- punkt {i} " + "tekst " * 12 for i in range(ile)) + "\n\n## Nagłówek końcowy\n\nTreść pod nagłówkiem.\n"
        strony = [p.extract_text() for p in PdfReader(io.BytesIO(markdown_do_pdf(md))).pages]
        for i, t in enumerate(strony):
            if "Nagłówek końcowy" in t:
                assert "Treść pod nagłówkiem" in t, (ile, i)


def test_opcje_zaawansowane_sa_zwiniete_domyslnie_i_rozwiniete_gdy_uzyte():
    at = AppTest.from_file(APP, default_timeout=60).run()
    ex = next(e for e in at.expander if e.label.startswith("Opcje zaawansowane"))
    assert not ex.proto.expanded
    at.checkbox(key="lotnisko").set_value(True).run()
    assert not at.exception
    assert next(e for e in at.expander if e.label.startswith("Opcje zaawansowane")).proto.expanded
