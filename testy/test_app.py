import itertools
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import model as M

APP = str(Path(__file__).parent.parent / "app.py")
P, _ = M.wczytaj_parametry()


def test_aplikacja_startuje_bez_wyjatkow():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert len(at.tabs) == 5


def test_trakcja_spalinowa_i_zerowe_wagi():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.radio[0].set_value("spalinowa").run()
    assert not at.exception
    for s in at.slider:
        s.set_value(0)
    at.run()
    assert not at.exception and at.error  # komunikat o zerowych wagach


@pytest.mark.parametrize("km,masa,obj,termin,trakcja", list(itertools.product(
    [1, 50, 700, 5000], [0.1, 20, 1000], [0, 40, 5000], [None, 0.5, 30], ["elektryczna", "spalinowa"])))
def test_wlasnosci_wynikow(km, masa, obj, termin, trakcja):
    w = M.oblicz_warianty(dict(km_drogowe=km, masa_t=masa, objetosc_m3=obj, termin_dni=termin), P, trakcja)
    for v in w.values():
        assert v["co2_kg"] > 0 and v["koszt_pln"] > 0 and v["czas_dni"] > 0
        assert all(x == x for x in (v["co2_kg"], v["koszt_pln"], v["czas_dni"]))
    assert w["Kolejowy"]["co2_kg"] < w["Drogowy"]["co2_kg"]


def test_brak_oceny_jest_napisem_a_nie_none():
    """Kolejowy bez bocznicy nie ma oceny. Pusta komórka wyświetla się jako „None”, więc tabela ma dostać gotowy napis."""
    at = AppTest.from_file(APP, default_timeout=30).run()  # domyślnie bez bocznicy: kolej niedostępna
    ocena = at.dataframe[0].value["Ocena (niżej = lepiej)"]
    assert ocena["Kolejowy"] == "niedostępny lub poza terminem"
    assert not ocena.isna().any()
    assert float(ocena["Drogowy"].replace(",", ".")) >= 0


def _tabela(at):
    return at.dataframe[0].value


def test_tabela_ma_wszystkie_warianty_i_dostepnosc_zalezy_od_bocznic():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert list(_tabela(at).index) == M.WARIANTY
    d = _tabela(at)["Dostępny"]
    assert not d["Kolejowy"] and not d["Kolej z dowozem"] and d["Intermodalny"]

    at.checkbox[0].set_value(True).run()  # tylko nadawca
    d = _tabela(at)["Dostępny"]
    assert not d["Kolejowy"] and d["Kolej z dowozem"]
    assert _tabela(at)["Ocena (niżej = lepiej)"]["Kolej z dowozem"] != "niedostępny lub poza terminem"

    at.checkbox[1].set_value(True).run()  # obaj
    d = _tabela(at)["Dostępny"]
    assert d["Kolejowy"] and not d["Kolej z dowozem"]


def test_ostrzezenie_o_krotkiej_trasie_w_interfejsie():
    at = AppTest.from_file(APP, default_timeout=30).run()
    # domyślnie 700 km bez bocznic: poniżej progu kosztowego intermodalu (ok. 914 km przy parametrach PRZYKŁAD), więc jest uwaga o progu
    assert any("Trasa (700 km)" in w.value and "próg opłacalności" in w.value for w in at.warning)
    at.number_input[0].set_value(1500.0).run()
    assert not any("Trasa (" in w.value for w in at.warning)   # powyżej progu: bez ostrzeżenia
    at.number_input[0].set_value(80.0).run()
    assert any("Trasa (80 km)" in w.value for w in at.warning)
    at.number_input[0].set_value(250.0).run()
    assert any("Trasa (250 km)" in w.value and "krótsza niż" in w.value for w in at.warning)


def test_zakladka_pomoc_pokazuje_instrukcje_i_metodyke_bez_czesci_instalacyjnej():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    tekst = " ".join(m.value for m in at.markdown)
    assert "Import CSV i scenariusz" in tekst and "Wzór podstawowy" in tekst
    assert "pip install" not in tekst and "streamlit run" not in tekst   # sekcja „Uruchomienie” jest dla instalującego
    assert [e.label for e in at.expander if not e.label.startswith(("Co to znaczy", "Opcje zaawansowane", "Własne stawki", "Próg opłacalności"))] == ["Instrukcja użytkownika", "Metodyka obliczeń i ograniczenia"]


def test_przyklad_csv_do_pobrania_jest_poprawnym_plikiem():
    plik = (Path(__file__).parent.parent / "przyklad_zlecen.csv").read_bytes()
    wyn = M.przetworz_csv(M.wczytaj_csv(plik), P, {"co2": 5, "koszt": 3, "czas": 2})
    assert len(wyn) == 4


def test_samochod_jest_na_pierwszym_miejscu_a_inne_srodki_pod_nim():
    """Transport drogowy to w Polsce podstawa: jego dane i wynik idą pierwsze, kolej, wagi i porównanie dopiero potem."""
    at = AppTest.from_file(APP, default_timeout=30).run()
    zlecenie = at.tabs[0]
    assert [s.value for s in zlecenie.subheader] == ["Transport samochodowy", "Inne sposoby transportu", "Porównanie wariantów"]
    assert [n.key for n in zlecenie.number_input][:5] == ["km", "masa", "obj", "termin", "km_rail"]
    assert len(zlecenie.radio) == 1 and len(zlecenie.slider) == 3  # trakcja i wagi nie stoją już nad formularzem
    karty = [m.value for m in zlecenie.markdown if 'class="karty"' in m.value]
    drogowy = _tabela(at).loc["Drogowy"]
    assert len(karty) == 2 and "CO₂e samochodem" in karty[0]  # wynik samochodu przed rekomendacją
    assert f"{drogowy['CO₂e [kg]']:,.0f} kg CO₂e" in karty[0]
    assert f"{drogowy['Koszt [PLN]']:,.0f} PLN" in karty[0]
    assert 'dnia</span>' in karty[0]  # po liczbie z przecinkiem: „0,5 dnia”, nie „0,5 dni”
