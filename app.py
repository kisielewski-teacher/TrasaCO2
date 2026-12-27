"""Kalkulator śladu węglowego transportu. Uruchomienie: streamlit run app.py"""
import re
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from trasaco2 import mapa
from trasaco2 import model as M
from trasaco2 import routing
from trasaco2 import styl
from trasaco2.report import markdown_do_docx, markdown_do_pdf, raport_pdf, raport_zbiorczy_pdf, szablon_esg_md

st.set_page_config(page_title="Kalkulator śladu węglowego transportu", layout="wide")
# Polskie napisy w polu wgrywania pliku (Streamlit nie ma lokalizacji tych tekstów).
st.markdown("""<style>
[data-testid="stFileUploaderDropzoneInstructions"] > div > span:nth-child(1) { font-size: 0 !important; }
[data-testid="stFileUploaderDropzoneInstructions"] > div > span:nth-child(1)::before { content: "Przeciągnij plik CSV tutaj"; font-size: 1rem; }
[data-testid="stFileUploaderDropzoneInstructions"] > div > span:nth-child(2) { font-size: 0 !important; }
[data-testid="stFileUploaderDropzoneInstructions"] > div > span:nth-child(2)::before { content: "Maksymalnie 200 MB, format CSV"; font-size: 0.875rem; }
[data-testid="stFileUploaderDropzone"] button { font-size: 0 !important; }
[data-testid="stFileUploaderDropzone"] button::before { content: "Wybierz plik"; font-size: 1rem; }
/* Jasny motyw: szary tekst pomocniczy w polu pliku miał kontrast ok. 3,5:1, a WCAG AA wymaga 4,5:1. */
@media (prefers-color-scheme: light) {
  [data-testid="stFileUploader"] small, [data-testid="stFileUploader"] span { color: #4a4d5a !important; }
  [data-testid="stMultiSelect"] [data-baseweb="select"] div:not(:has(*)) { color: #4a4d5a !important; }
}
/* Cele dotykowe co najmniej 44 x 44 px (zasada projektu, WCAG 2.5.5): Streamlit domyślnie daje 22-40 px. */
button { min-width: 44px !important; min-height: 44px !important; }
button[role="tab"] { flex-shrink: 0; white-space: nowrap; }  /* bez tego wymuszone 44 px strzałki przewijania ściska zakładki */
[data-baseweb="input"], [data-baseweb="base-input"] { min-height: 44px; }
input[type="text"], input[type="number"] { min-height: 44px; box-sizing: border-box; }
[data-testid="stRadio"] label, [data-testid="stCheckbox"] label { min-height: 44px; align-items: center; }
[data-testid="stSlider"] [data-baseweb="slider"] { min-height: 44px; }
[data-baseweb="select"] > div { min-height: 44px; }
/* Paski narzędzi nad tabelami i wykresami (Download as CSV, Search, Fullscreen, Show data) są po angielsku, a pobranie CSV mamy własnym przyciskiem. */
[data-testid="stElementToolbar"] { display: none !important; }
/* Ikona kotwicy przy nagłówkach (16 px, widoczna tylko po najechaniu) i menu eksportu wykresu (26 px) są zbędne. */
[data-testid="stHeaderActionElements"], .vega-embed details { display: none !important; }
/* Streamlit ustawia html { font-size: 16px } i ignoruje domyślny rozmiar czcionki wybrany w przeglądarce (WCAG 1.4.4). */
html { font-size: 100% !important; }
/* Preferencja systemowa „ogranicz ruch” (WCAG 2.3.3): Streamlit sam jej nie uwzględnia. */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important; animation-iteration-count: 1 !important; animation-delay: 0s !important;
    transition-duration: 0.01ms !important; transition-delay: 0s !important; scroll-behavior: auto !important;
  }
}
/* Widoczny fokus klawiatury (WCAG 2.4.7): Streamlit nie rysuje go przy zakładkach, kontenerze i przyciskach tabel. */
[data-testid="stMain"]:focus-visible { outline: 2px solid #1a73e8; outline-offset: -2px; }
button[role="tab"]:focus-visible { outline: 2px solid #1a73e8; outline-offset: -2px; }
[data-baseweb="select"]:focus-within > div { outline: 2px solid #1a73e8; outline-offset: 1px; }
</style>""", unsafe_allow_html=True)
st.markdown(styl.CSS, unsafe_allow_html=True)
P, DF_P = M.wczytaj_parametry()


def po_polsku(df, miejsca):
    """Tabela z przecinkiem dziesiętnym: miejsca = {kolumna: liczba miejsc}. Dane pod spodem zostają liczbami (sortowanie)."""
    return df.style.format({k: (lambda v, m=m: M.liczba_pl(v, m)) for k, m in miejsca.items() if k in df.columns}, na_rep="")

# Streamlit renderuje <html lang="en">: czytniki ekranu czytałyby polski tekst angielską wymową.
components.html("<script>window.parent.document.documentElement.lang = 'pl';</script>", height=0)
# Baner „Brak połączenia”: Streamlit sam pokazuje rozłączenie poza widocznym fragmentem strony, a wyniki zostają nieaktualne.
# Skrypt działa w oknie nadrzędnym (setInterval rodzica przeżywa odświeżanie iframe) i co kilka sekund pyta serwer o stan.
components.html("""<script>(function () {
  var w = window.parent, d = w.document;
  if (w.__brakPolaczenia) return;
  w.__brakPolaczenia = true;
  var b = d.createElement('div');
  b.id = 'brak-polaczenia'; b.setAttribute('role', 'alert'); b.hidden = true;
  b.textContent = 'Brak połączenia z serwerem. Wyniki na ekranie mogą być nieaktualne. Połączenie wróci samo, gdy sieć znów zadziała.';
  b.style.cssText = 'position:fixed;left:12px;right:12px;bottom:16px;margin:0 auto;width:fit-content;z-index:2147483647;max-width:640px;' +
    'padding:12px 18px;border-radius:12px;background:#7a1f1f;color:#ffffff;font:600 15px/1.4 sans-serif;box-shadow:0 6px 24px rgba(0,0,0,.35);';
  d.body.appendChild(b);
  function sprawdz() {
    w.fetch('/_stcore/health', { cache: 'no-store' }).then(function (r) { b.hidden = r.ok; }, function () { b.hidden = false; });
  }
  w.setInterval(sprawdz, 3000);
  w.addEventListener('offline', function () { b.hidden = false; });
  w.addEventListener('online', sprawdz);
})();</script>""", height=0)
st.title("Kalkulator śladu węglowego transportu")
st.markdown(styl.BANER, unsafe_allow_html=True)
st.warning("Wyniki to szacunki na podstawie domyślnych współczynników. Parametry oznaczone w zakładce "
           "„Źródła” jako PRZYKŁAD lub DO WERYFIKACJI trzeba sprawdzić, zanim raport trafi do klienta.")

# Własne stawki z ofert: pola są na dole strony, a wartości z poprzedniego przebiegu (session_state) działają od razu, bo P jest potrzebne przed zakładkami.
P0 = dict(P)   # wartości domyślne do podpowiedzi
P, DF_P = M.z_nadpisaniami(P, DF_P, {k: st.session_state.get(f"nadp_{k}", P[k]) for k in M.NADPISYWALNE})

t1, t2, t3, t4, t5 = st.tabs(["Pojedyncze zlecenie", "Import CSV i scenariusz", "Źródła i walidacja", "Pomoc", "Dla komisji"])

with t1:
    c = st.columns(3)
    st.session_state.setdefault("skad", "Słupsk")
    st.session_state.setdefault("dokad", "Katowice")
    skad, dokad = c[0].text_input("Skąd", key="skad"), c[1].text_input("Dokąd", key="dokad")
    klient = c[2].text_input("Klient (do raportu)", key="klient")
    # Trzy kolumny zamiast pięciu: przyciski +/- mają po 44 px (cel dotykowy), więc w wąskim polu ucinałyby wartość.
    # Wartości początkowe przez session_state (przycisk z mapy też je zmienia; podanie `value` razem z session_state daje ostrzeżenie Streamlit).
    st.session_state.setdefault("km", 700.0)
    st.session_state.setdefault("km_rail", 0.0)
    st.session_state.setdefault("km_lot", 0.0)
    for k, v in (("masa", 20.0), ("obj", 40.0), ("termin", 3.0), ("klasa", M.KLASY_DOSTEPNE[0]), ("paliwo", M.PALIWO_DOMYSLNE), ("kierowcy", 1), ("euro", M.EURO_DOMYSLNE), ("rok_etoll", M.ETOLL_ROK_DOMYSLNY), ("powrot", M.POWROT_WLICZONY), ("ladunek", M.LADUNKI_KOLEJ[0]),
                 ("b_nadawca", False), ("b_odbiorca", False), ("terminal_n", ""), ("terminal_o", ""), ("dowoz_n", 0.0), ("dowoz_o", 0.0), ("lotnisko", False), ("droga_wodna", False), ("port_morski", False),
                 ("chlodnia", False), ("km_wod", 0.0), ("km_mor", 0.0), ("typ_statku", M.STATEK_DOMYSLNY)):
        st.session_state.setdefault(k, v)

    def _ustaw_mape(przebiegi):
        # Mapa pamięta, dla jakich miejscowości powstała: po ich zmianie znika, zamiast pokazywać starą trasę.
        st.session_state["mapa"] = dict(przebiegi, skad=st.session_state["skad"], dokad=st.session_state["dokad"])

    def _licz_km():
        st.session_state.pop("mapa", None)
        try:
            drogowe, kolejowe, ostrzezenie = routing.odleglosci(st.session_state["skad"], st.session_state["dokad"])
        except routing.BladTrasy as e:
            st.session_state["km_info"] = str(e)
            return
        st.session_state["km"] = min(20000.0, drogowe)
        if kolejowe is not None:
            st.session_state["km_rail"] = min(20000.0, kolejowe)
        st.session_state["km_info"] = ostrzezenie
        try:
            przebiegi = routing.przebiegi(st.session_state["terminal_n"].strip() or st.session_state["skad"],
                                          st.session_state["terminal_o"].strip() or st.session_state["dokad"])
            if st.session_state["terminal_n"].strip() or st.session_state["terminal_o"].strip():
                przebiegi["droga"] = routing.przebiegi(st.session_state["skad"], st.session_state["dokad"])["droga"]
            _ustaw_mape(dict(przebiegi, kolej=przebiegi["kolej"] if kolejowe is not None else None))
        except routing.BladTrasy:
            pass  # sama mapa nie jest potrzebna do wyniku
        try:
            dn, do, km_term = routing.odleglosci_terminali(st.session_state["skad"], st.session_state["dokad"],
                                                           st.session_state["terminal_n"], st.session_state["terminal_o"])
        except routing.BladTrasy as e:
            st.session_state["km_info"] = f"Terminal intermodalny: {e}"
        else:
            if km_term is not None:
                st.session_state["km_rail"] = min(20000.0, km_term)
                st.session_state["dowoz_n"] = min(20000.0, dn) if dn is not None else 0.0
                st.session_state["dowoz_o"] = min(20000.0, do) if do is not None else 0.0
        try:
            st.session_state["km_lot"] = min(20000.0, routing.odleglosc_prosta_km(st.session_state["skad"], st.session_state["dokad"]))
        except routing.BladTrasy:
            pass  # brak odległości lotniczej: zostaje szacunek z odległości drogowej
    st.button("Oblicz odległości z mapy (droga i kolej)", on_click=_licz_km)

    def _pokaz_przyklad():
        """Wypełnia formularz gotowym, realistycznym przypadkiem (Gdańsk – Wrocław, bocznice po obu stronach), bez wpisywania i bez sieci."""
        st.session_state.update(M.PRZYKLAD_POKAZOWY)
        st.session_state["km_info"] = ""
        _ustaw_mape(mapa.przyklad())
    st.button("Pokaż przykład", on_click=_pokaz_przyklad, key="pokaz_przyklad",
              help="Wypełnia formularz przykładowym zleceniem Gdańsk – Wrocław (24 t, termin 5 dni, bocznice po obu stronach), żeby od razu zobaczyć porównanie wariantów. Lotnisko, drogę wodną i port możesz zaznaczyć sam.")
    st.caption("Nazwy miejscowości są wysyłane do serwerów OpenStreetMap (Nominatim), OSRM (trasa drogowa) i OpenRailRouting (trasa po torach). "
               "Odległość kolejowa to szacunek między głównymi stacjami obu miejscowości (albo miejscowości terminali, jeśli je podasz), a dowóz do terminala to trasa drogowa. Wartości można poprawić ręcznie.")
    if st.session_state.get("km_info"):
        st.warning(st.session_state["km_info"])
    trasy_mapy = st.session_state.get("mapa")
    if trasy_mapy and (trasy_mapy["skad"], trasy_mapy["dokad"]) != (skad, dokad):
        trasy_mapy = None
    if trasy_mapy and (rysunek := mapa.svg_mapy(skad, dokad, trasy_mapy["droga"], trasy_mapy["kolej"])):
        st.markdown(rysunek, unsafe_allow_html=True)
    st.subheader("Transport samochodowy")
    c = st.columns(3)
    km = c[0].number_input("Odległość drogowa [km]", 1.0, 20000.0, key="km")
    masa = c[1].number_input("Masa [t]", 0.1, 10000.0, key="masa")
    klasa = c[2].selectbox("Klasa pojazdu drogowego", M.KLASY_DOSTEPNE, key="klasa",
                           help="„Automatycznie z masy” dobiera najmniejszą klasę, której orientacyjna ładowność wystarcza na całą masę.")
    if klasa == M.KLASA_AUTO:
        c[2].caption(f"Dobrana klasa: {M.klasa_z_masy(masa)}")
    c = st.columns(3)
    obj = c[0].number_input("Objętość [m³]", 0.0, 100000.0, key="obj")
    termin = c[1].number_input("Termin [dni] (0 = brak)", 0.0, 365.0, key="termin")
    paliwo = c[2].selectbox("Paliwo pojazdu drogowego", M.PALIWA, key="paliwo",
                            help="CNG i LNG: wartości z GLEC Table 8 tam, gdzie tabela je podaje; dla pozostałych klas diesel razy proporcja gaz/diesel z GLEC dla zestawu 34–40 t (szacunek). HVO: diesel razy stosunek WTW z Defra 2026, bez biogenicznego CO₂. Elektryczny: zużycie energii z GLEC Table 11 razy polski wskaźnik sieci (wybór pojawi się pod spodem). Koszt i czas bez zmian.")
    prad = M.PRAD_DOMYSLNY
    if paliwo == "Elektryczny":
        prad = c[2].selectbox("Prąd do ładowania", list(M.PRADY), key="prad",
                              help="Domyślnie urzędowy wskaźnik CO₂e, ten sam co dla kolei. Drugi to sam CO₂ ze spalania w elektrowniach (KOBiZE), czyli dolne oszacowanie.")
    c = st.columns(3)
    kierowcy = c[0].selectbox("Kierowcy", M.KIEROWCY, key="kierowcy",
                              help="Czas przewozu drogowego uwzględnia przerwy i odpoczynek kierowcy (rozp. (WE) 561/2006): jeden kierowca robi 45 min przerwy po 4,5 h jazdy "
                                   "i 11 h odpoczynku po 9 h jazdy. Załoga dwuosobowa jedzie na zmianę (uproszczenie).")
    euro = c[1].selectbox("Norma Euro pojazdu", list(M.EURO), key="euro",
                          help="Wpływa tylko na opłatę e-TOLL (stawki 2026 dla pojazdów powyżej 3,5 t, zależne od klasy masy, normy Euro i kategorii drogi). "
                               "Emisje CO₂e z GLEC nie zależą od normy Euro. Udziały dróg płatnych to parametry udzial_drog_as i udzial_drog_gpg (PRZYKŁAD).")
    rok_etoll = c[2].selectbox("Rok stawek e-TOLL", M.ETOLL_LATA, key="rok_etoll",
                               help="Stawki opłaty elektronicznej z obwieszczeń Ministra Infrastruktury: 2026 (M.P. 2025 poz. 1244) i 2027 (M.P. 2026 poz. 1185).")
    c = st.columns(3)
    powrot = c[0].selectbox("Powrót pojazdu", M.POWROTY, key="powrot",
                            help="Domyślnie puste przebiegi są w stawce przewoźnika. „Pusty powrót doliczony” dolicza kilometry powrotu bez ładunku "
                                 "(parametr koszt_pusty_km, PRZYKŁAD, oraz opłata e-TOLL) na każdym odcinku drogowym. Emisje CO₂e bez zmian: współczynniki GLEC zawierają średni udział pustych przebiegów.")
    wynik_samochodu = st.container()  # wypełniany po obliczeniach (zależy też od chłodni z opcji zaawansowanych)

    st.subheader("Inne sposoby transportu")
    c = st.columns(3)
    km_rail = c[0].number_input("Odległość kolejowa [km] (0 = jak drogowa)", 0.0, 20000.0, key="km_rail")
    ladunek = c[1].selectbox("Ładunek na kolei", M.LADUNKI_KOLEJ, key="ladunek",
                             help="Współczynniki z GLEC v3.1 (Table 4 i 5) zależą od rodzaju ładunku, np. kontener jest niższy od średniej, a samochody wyższe. Wariant intermodalny zawsze liczy kontener.")
    trakcja = c[2].radio("Trakcja kolejowa", list(M.TRAKCJE), index=list(M.TRAKCJE).index(M.TRAKCJA_DOMYSLNA),
                         help="Domyślnie polski miks energii z urzędowym wskaźnikiem CO₂e (szacunek). „elektryczna” to średnia UE z GLEC, „elektryczna (Polska)” to sam CO₂ ze spalania wg KOBiZE.")
    c = st.columns(3)
    b_nadawca = c[0].checkbox("Nadawca ma bocznicę kolejową", key="b_nadawca")
    b_odbiorca = c[1].checkbox("Odbiorca ma bocznicę kolejową", key="b_odbiorca")
    c = st.columns(2)
    terminal_n = c[0].text_input("Terminal intermodalny nadawcy (miejscowość, opcjonalnie)", key="terminal_n",
                                 help="Gdy podasz, przycisk „Oblicz odległości z mapy” policzy dowóz od nadawcy do tej miejscowości i kolej od jej stacji.")
    terminal_o = c[1].text_input("Terminal intermodalny odbiorcy (miejscowość, opcjonalnie)", key="terminal_o",
                                 help="Gdy podasz, przycisk „Oblicz odległości z mapy” policzy dowóz od tej miejscowości do odbiorcy i kolej do jej stacji.")
    c = st.columns(2)
    dowoz_n = c[0].number_input("Dowóz do terminala nadawcy [km] (0 = domyślny)", 0.0, 20000.0, key="dowoz_n",
                                help="Odległość drogowa od nadawcy do terminala. 0 oznacza wartość domyślną z parametru dowoz_km (PRZYKŁAD).")
    dowoz_o = c[1].number_input("Dowóz od terminala odbiorcy [km] (0 = domyślny)", 0.0, 20000.0, key="dowoz_o",
                                help="Odległość drogowa od terminala do odbiorcy. 0 oznacza wartość domyślną z parametru dowoz_km (PRZYKŁAD).")
    with st.expander("Opcje zaawansowane: lotnisko, droga wodna, port morski, chłodnia",
                     expanded=any(st.session_state.get(k) for k in ("lotnisko", "droga_wodna", "port_morski", "chlodnia"))):
        c = st.columns(4)
        lotnisko = c[0].checkbox("Lotnisko cargo przy nadawcy i odbiorcy", key="lotnisko", help="Odblokowuje wariant lotniczy (dowóz drogowy, przelot, dowóz drogowy).")
        droga_wodna = c[1].checkbox("Droga wodna przy nadawcy i odbiorcy", key="droga_wodna", help="Odblokowuje wariant wodny śródlądowy (dowóz drogowy do portu, żegluga, dowóz).")
        km_lot = c[2].number_input("Odległość lotnicza [km] (0 = szacunek)", 0.0, 20000.0, key="km_lot",
                                   help="Po linii prostej; przycisk z mapy wpisuje ją między miejscowościami (nie między lotniskami). Gdy 0, aplikacja przyjmuje część odległości drogowej (parametr wsp_lot, PRZYKŁAD).")
        km_wod = c[3].number_input("Odległość wodna [km] (0 = szacunek)", 0.0, 20000.0, key="km_wod",
                                   help="Po drodze wodnej. Gdy 0, aplikacja przyjmuje wielokrotność odległości drogowej (parametr wsp_woda, PRZYKŁAD).")
        c = st.columns(2)
        rodzaj_lotu = c[0].selectbox("Rodzaj przewozu lotniczego", list(M.LOTY), help="GLEC v3.1 Table 1: frachtowiec jest bardziej emisyjny na krótkich trasach, luk pasażerski na długich.")
        typ_statku = c[1].selectbox("Typ statku śródlądowego", list(M.STATKI), key="typ_statku",
                                    help="GLEC v3.1 Table 2: mniejsze statki są wyraźnie bardziej emisyjne na tonokilometr.")
        c = st.columns(3)
        port_morski = c[0].checkbox("Port morski przy nadawcy i odbiorcy", key="port_morski", help="Odblokowuje wariant morski (dowóz drogowy do portu, rejs, dowóz).")
        km_mor = c[1].number_input("Odległość morska [km] (0 = szacunek)", 0.0, 20000.0, key="km_mor",
                                   help="Najkrótsza trasa morska między portami. Gdy 0, aplikacja przyjmuje odległość drogową (parametr wsp_morze, PRZYKŁAD).")
        typ_morski = c[2].selectbox("Rodzaj statku morskiego", list(M.STATKI_MORSKIE),
                                    help="GLEC v3.1 Table 14 (kontenerowiec, średnia branży, na TEU-km) i Table 13 (masowce wg nośności, na tkm). "
                                         "Kontenerowiec jest przeliczany na tonokilometry wg masy ładunku na TEU (parametr t_na_teu, PRZYKŁAD).")
        chlodnia = st.checkbox("Transport w kontrolowanej temperaturze (chłodnia)", key="chlodnia",
                               help="GLEC v3.1 zaleca podwyżkę 12% do współczynników CO₂e drogi (pojazdy powyżej 3,5 t) i kolei. Nie obejmuje emisji czynnika chłodniczego, "
                                    "a koszt i czas pozostają bez zmian.")
        czynnik = st.selectbox("Czynnik chłodniczy agregatu (tylko dla chłodni)", list(M.CZYNNIKI), disabled=not chlodnia,
                               help="Doliczenie rocznego wycieku czynnika z agregatu naczepy (GLEC v3.1 Module 3: 5,5 kg i 32,5% rocznie) rozłożonego na godziny jazdy "
                                    "drogowej (parametr godz_chlodni_rok, PRZYKŁAD). Dotyczy tylko części drogowej.")
    zl = dict(skad=skad, dokad=dokad, km_drogowe=km, km_kolejowe=km_rail or None, dowoz_nadawca_km=dowoz_n or None, dowoz_odbiorca_km=dowoz_o or None, masa_t=masa,
              objetosc_m3=obj, termin_dni=termin or None, klasa_pojazdu=klasa, paliwo_drogowe=paliwo, prad_ladowania=prad, kierowcy=kierowcy, norma_euro=euro, rok_etoll=rok_etoll, powrot_pojazdu=powrot, ladunek_kolej=ladunek, chlodnia=chlodnia, czynnik_chlodniczy=czynnik,
              bocznica_nadawca=b_nadawca, bocznica_odbiorca=b_odbiorca,
              lotnisko=lotnisko, droga_wodna=droga_wodna, rodzaj_lotu=rodzaj_lotu, statek=typ_statku,
              port_morski=port_morski, km_morskie=km_mor or None, statek_morski=typ_morski, km_lotnicze=km_lot or None, km_wodne=km_wod or None)
    w = M.oblicz_warianty(zl, P, trakcja)
    wynik_samochodu.markdown(styl.karty_samochodu(w["Drogowy"]), unsafe_allow_html=True)

    st.subheader("Porównanie wariantów")
    with st.container(border=True):
        st.markdown("**Ważenie kryteriów**")
        c = st.columns(3)
        wagi = {"co2": c[0].slider("CO₂e", 0, 10, 5), "koszt": c[1].slider("Koszt", 0, 10, 3), "czas": c[2].slider("Czas", 0, 10, 2)}
        if sum(wagi.values()) == 0:
            st.error("Ustaw choć jedną wagę powyżej 0")
            st.stop()
    oc = M.ranking(w, wagi)
    tab = pd.DataFrame(w).T.rename(columns={"co2_kg": "CO₂e [kg]", "koszt_pln": "Koszt [PLN]",
                                            "czas_dni": "Czas [dni]", "na_czas": "W terminie",
                                            "dostepny": "Dostępny"})
    tab = tab.astype({"CO₂e [kg]": float, "Koszt [PLN]": float, "Czas [dni]": float, "W terminie": bool, "Dostępny": bool})
    # Ocena jako gotowy tekst: puste komórki tabeli Streamlit wyświetla jako „None”, a nie jako napis zastępczy.
    tab["Ocena (niżej = lepiej)"] = [M.liczba_pl(oc[n], 2) if oc[n] is not None else "niedostępny lub poza terminem" for n in tab.index]
    st.dataframe(po_polsku(tab, {"CO₂e [kg]": 0, "Koszt [PLN]": 0, "Czas [dni]": 1}), width="stretch")
    if uwaga := M.uwaga_o_wskazniku([zl], trakcja):
        st.caption(uwaga)
    if not (lotnisko and droga_wodna and port_morski):
        st.caption("Warianty lotniczy, wodny śródlądowy i morski są dostępne po zaznaczeniu pól „Lotnisko cargo”, „Droga wodna” i „Port morski”. Ich koszt i czas to wartości przykładowe (PRZYKŁAD).")
    with st.expander("Próg opłacalności kolei dla tego zlecenia (od ilu km kolej wygrywa z drogą)"):
        pr = M.progi_oplacalnosci(zl, P, trakcja)
        def _km(v):
            if v is None:
                return f"na żadnej (do {M.liczba_pl(M.MAKS_KM_PROGU)} km)"
            return "na każdej trasie" if v == 0 else f"od ok. {M.liczba_pl(v)} km"
        st.markdown("| Wariant | Tańszy niż drogowy | Mniej CO₂e niż drogowy | Szybszy niż drogowy |\n|---|---|---|---|\n" +
                    "\n".join(f"| {n} | {_km(v['koszt'])} | {_km(v['co2'])} | {_km(v['czas'])} |" for n, v in pr.items()))
        st.caption("Liczone z modelu dla tego zlecenia (masa, klasa pojazdu, ładunek, dowozy, stawki z sekcji „Własne stawki”), przy tej samej proporcji "
                   "kilometrów kolejowych do drogowych. Wynik zależy od parametrów PRZYKŁAD, więc to wskazówka, nie gwarancja. "
                   "Wariant bez wymaganych bocznic może być niedostępny dla tego zlecenia.")
    for ostrzezenie in M.ostrzezenia(zl, P, trakcja):
        st.warning(ostrzezenie)
    best = M.najlepszy(w, wagi)
    if not (b_nadawca and b_odbiorca):
        if b_nadawca or b_odbiorca:
            st.info("Bocznica tylko po jednej stronie: kolej wymaga jednego dowozu i przeładunku (wariant „Kolej z dowozem”). "
                    "Kolej „od bocznicy do bocznicy” wymaga bocznic po obu stronach.")
        else:
            st.info("Bez bocznicy kolej wymaga dowozu i przeładunku po obu stronach, czyli wariantu intermodalnego. "
                    "Bocznica u nadawcy lub odbiorcy odblokuje wariant „Kolej z dowozem”.")
    if best:
        st.markdown(styl.karty_wynikow(best, w), unsafe_allow_html=True)
        with st.expander(f"Co to znaczy w praktyce? Emisja wariantu „{best}” w codziennych odpowiednikach"):
            for o in M.odpowiedniki(w[best]["co2_kg"]):
                st.markdown(f"- **{M.format_ilosci(o['ilosc'])} {o['jednostka']}**: {o['nazwa']}")
            st.caption("Przeliczenia orientacyjne, służą zobrazowaniu skali. Współczynniki i ich status (część brytyjska, drzewa do weryfikacji): zakładka „Pomoc”, metodyka.")
    else:
        st.warning("Żaden wariant nie mieści się w terminie")
    wykres = tab[tab["Dostępny"]][["CO₂e [kg]"]].rename(columns={"CO₂e [kg]": "CO₂e (kg)"}).rename_axis("Wariant").reset_index()  # nawiasy [] w nazwie pola Vega czyta jak ścieżkę
    wykres["opis"] = [M.liczba_pl(v) for v in wykres["CO₂e (kg)"]]
    baza = alt.Chart(wykres).encode(x=alt.X("Wariant:N", sort=[n for n in M.WARIANTY if tab.loc[n, "Dostępny"]], axis=alt.Axis(labelAngle=0, labelLimit=140, title=None)),
                                    y=alt.Y("CO₂e (kg):Q", axis=alt.Axis(title="CO₂e [kg]", labelExpr="replace(format(datum.value, ',.0f'), /,/g, '\\u00a0')")))
    # Rekomendacja ma osobny kolor (kontrast co najmniej 3:1 w obu trybach) i podpis, żeby nie polegać na samym kolorze.
    kolor = alt.condition(alt.FieldEqualPredicate(field="Wariant", equal=best or ""), alt.value("#b45309"), alt.value("#14b8a6"))
    st.altair_chart(baza.mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6).encode(color=kolor)
                    + baza.mark_text(dy=-8, fontWeight="bold", color="#ffffff" if st.context.theme.type == "dark" else "#1f2933").encode(text=alt.Text("opis:N")), width="stretch")
    if best:
        st.caption(f"Pomarańczowy słupek to rekomendacja przy bieżących wagach: „{best}”.")
    if not tab["Dostępny"].all():
        st.caption("Wykres pokazuje tylko dostępne warianty: „" + "”, „".join(tab.index[~tab["Dostępny"]]) + "” (niedostępne) są w tabeli.")
    walid = st.session_state.get("walidacja")
    st.caption("Koszty, prędkości i czasy to przykłady (status PRZYKŁAD). Stawki z ofert przewoźników wpiszesz w sekcji „Własne stawki i czasy” na dole strony.")
    pelne = st.checkbox("Pełna tabela źródeł w raporcie PDF (ok. 20 stron zamiast kilku)", key="pdf_pelne")
    st.download_button("Pobierz raport PDF", raport_pdf(zl, w, oc, wagi, trakcja, DF_P, klient, walid, P, pelne, mapa=trasy_mapy),
                       file_name="raport_co2.pdf", mime="application/pdf")

with t2:
    st.write("Kolumny CSV: " + ", ".join(M.KOLUMNY_CSV) + ". Opcjonalnie: km_kolejowe, km_lotnicze, km_wodne, lotnisko i droga_wodna (tak/nie; bez nich wariant lotniczy i wodny śródlądowy są niedostępne), rodzaj_lotu (" + ", ".join(M.LOTY) + "), statek (" + ", ".join(M.STATKI) + "), chlodnia (tak/nie), czynnik_chlodniczy (" + ", ".join(M.CZYNNIKI) + "), port_morski (tak/nie; odblokowuje wariant morski), km_morskie, statek_morski (" + ", ".join(M.STATKI_MORSKIE) + "), obecny_wariant (np. Drogowy/Kolejowy/Intermodalny), "
             "bocznica_nadawca i bocznica_odbiorca (tak/nie; bez bocznic kolej jest niedostępna) albo samo bocznica (dla obu stron), "
             "klasa_pojazdu (" + ", ".join(M.KLASY_DOSTEPNE) + "; puste = " + M.KLASA_DOMYSLNA + "), "
             "dowoz_nadawca_km i dowoz_odbiorca_km (dowóz do terminala w km; puste = domyślny " + f"{P['dowoz_km']:g}" + " km, 0 = terminal na miejscu), powrot_pojazdu (" + ", ".join(M.POWROTY) + "; puste = " + M.POWROT_WLICZONY + "), norma_euro (" + ", ".join(M.EURO) + "; puste = " + M.EURO_DOMYSLNE + "), rok_etoll (" + ", ".join(map(str, M.ETOLL_LATA)) + "; puste = " + str(M.ETOLL_ROK_DOMYSLNY) + "), kierowcy (" + ", ".join(map(str, M.KIEROWCY)) + "; puste = 1), paliwo_drogowe (" + ", ".join(M.PALIWA) + "; puste = " + M.PALIWO_DOMYSLNE + "), prad_ladowania (tylko dla elektrycznego: " + "; ".join(M.PRADY) + "; puste = " + M.PRAD_DOMYSLNY + "), "
             "ladunek_kolej (" + ", ".join(M.LADUNKI_KOLEJ) + "; puste = " + M.LADUNEK_SREDNI + "), "
             "chlodnia (tak/nie: transport w kontrolowanej temperaturze, +12% CO₂e drogi i kolei).")
    st.download_button("Pobierz przykładowy plik CSV", (Path(__file__).parent / "przyklad_zlecen.csv").read_bytes(),
                       file_name="przyklad_zlecen.csv", mime="text/csv")
    plik = st.file_uploader("Lista zleceń (CSV)", type="csv")
    if plik:
        try:
            wyn = M.przetworz_csv(M.wczytaj_csv(plik.getvalue()), P, wagi, trakcja)
        except ValueError as e:
            st.error(str(e))
            st.stop()
        st.dataframe(po_polsku(wyn[["id", "skad", "dokad", "km_drogowe", "masa_t", "rekomendacja"]], {"km_drogowe": 0, "masa_t": 2}), width="stretch")
        st.subheader("Scenariusz „co by było, gdybyśmy zmienili środek transportu”")
        c = st.columns(3)
        cel = c[0].selectbox("Zmień na", M.WARIANTY, index=M.WARIANTY.index("Intermodalny"))
        min_km = c[1].number_input("Tylko trasy od [km]", 0.0, 20000.0, 300.0)
        trasy = c[2].multiselect("Tylko wybrane trasy (puste = wszystkie)", sorted(set(wyn["skad"] + " - " + wyn["dokad"])),
                              placeholder="Wybierz trasy")
        sc, ile = M.scenariusz(wyn, cel, min_km, trasy)
        if uwaga := M.uwaga_o_wskazniku(wyn.to_dict("records"), trakcja):
            st.caption(uwaga)
        s = sc[["co2_baza", "co2_scen", "koszt_baza", "koszt_scen", "czas_baza", "czas_scen"]].sum()
        m = st.columns(3)
        for kol, etykieta, f, co in ((m[0], "CO₂e [kg]", 0, "co2"), (m[1], "Koszt [PLN]", 0, "koszt"), (m[2], "Łączny czas [dni]", 1, "czas")):
            kol.metric(etykieta, M.liczba_pl(s[f"{co}_scen"], f), M.liczba_pl(s[f"{co}_scen"] - s[f"{co}_baza"], f, True), delta_color="inverse")
        st.caption(f"Zmieniono {ile} z {len(sc)} zleceń; pozostałe nie spełniały filtrów lub terminu.")
        st.dataframe(po_polsku(sc, {"co2_baza": 0, "co2_scen": 0, "koszt_baza": 0, "koszt_scen": 0, "czas_baza": 1, "czas_scen": 1}), width="stretch")
        st.download_button("Pobierz wyniki (CSV)", M.bezpieczny_csv(sc), "scenariusz.csv", "text/csv")
        pelne_zb = st.checkbox("Pełna tabela źródeł w raporcie zbiorczym", key="pdf_zb_pelne")
        st.download_button("Pobierz raport zbiorczy (PDF)",
                           raport_zbiorczy_pdf(sc, ile, cel, min_km, trasy, trakcja, wagi, DF_P, P, klient, wyn, pelne_zb),
                           file_name="raport_zbiorczy_co2.pdf", mime="application/pdf")
        esg = szablon_esg_md(sc, wyn, trakcja, DF_P, klient)
        st.download_button("Pobierz szkic fragmentu raportu ESG (zakres 3, kat. 4)", esg.encode("utf-8"),
                           file_name="esg_zakres3_kat4.md", mime="text/markdown")
        st.download_button("Pobierz szkic raportu ESG jako dokument Word", markdown_do_docx(esg), file_name="esg_zakres3_kat4.docx",
                           mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")

with t3:
    st.dataframe(DF_P[["klucz", "wartosc", "jednostka", "zrodlo", "rok", "zalozenia", "status"]].style.format({"wartosc": lambda v: f"{v:g}".replace(".", ",")}), width="stretch",
                 column_config={"klucz": "Klucz", "wartosc": "Wartość", "jednostka": "Jednostka", "zrodlo": "Źródło", "rok": "Rok", "zalozenia": "Założenia", "status": "Status"})
    st.subheader("Walidacja względem kalkulatora referencyjnego")
    st.write("Wpisz wynik tego samego zlecenia z uznanego kalkulatora (np. EcoTransIT) dla wariantów, które porównałeś.")
    wal = {}
    c = st.columns(len(M.WARIANTY))
    for col, n in zip(c, M.WARIANTY):
        ref = col.number_input(f"{n}: wynik referencyjny [kg CO₂e]", 0.0, 1e9, 0.0, key=f"ref_{n}")
        if ref:
            d = M.odchylenie_proc(w[n]["co2_kg"], ref)
            col.metric("Odchylenie", f"{M.liczba_pl(d, 1, True)}%")
            wal[n] = (ref, d)
    st.session_state["walidacja"] = wal or None

with t4:
    # Dokumentacja z plików markdown; sekcja „Uruchomienie” dotyczy instalacji, a nie użytkownika aplikacji.
    def _dokument(nazwa):
        tekst = (Path(__file__).parent / "dokumentacja" / nazwa).read_text(encoding="utf-8")
        tekst = re.sub(r"## Uruchomienie.*?(?=\n## )", "", tekst, flags=re.S)
        tekst = re.sub(r"^# .*\n", "", tekst, count=1)  # tytuł jest w nazwie rozwijanej sekcji
        return re.sub(r"^## ", "#### ", tekst, flags=re.M)  # mniejsze nagłówki, żeby nie konkurowały z nagłówkami aplikacji
    with st.expander("Instrukcja użytkownika", expanded=True):
        st.markdown(_dokument("instrukcja.md"))
    with st.expander("Metodyka obliczeń i ograniczenia"):
        st.markdown(_dokument("metodyka.md"))

with t5:
    kom = M.podsumowanie_dla_komisji(Path(__file__).parent / "dokumentacja" / "dla_komisji.md", DF_P)
    st.markdown(kom)
    c = st.columns(2)
    c[0].download_button("Pobierz podsumowanie (PDF)", markdown_do_pdf(kom), file_name="TrasaCO2_podsumowanie.pdf", mime="application/pdf")
    c[1].download_button("Pobierz podsumowanie (Word)", markdown_do_docx(kom), file_name="TrasaCO2_podsumowanie.docx",
                         mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")

st.divider()
with st.expander("Własne stawki i czasy z ofert przewoźników (zastępują wartości PRZYKŁAD)",
                 expanded=any(P[k] != P0[k] for k in M.NADPISYWALNE)):
    st.caption("Domyślne wartości kosztów, prędkości i czasów to przykłady. Wpisz stawki z ofert, a obliczenia, raporty i import CSV użyją Twoich liczb "
               "(w tabeli źródeł i w raporcie dostaną status UŻYTKOWNIK). Zmiana działa od razu po wpisaniu.")
    kol = st.columns(3)
    for i, (klucz, (nazwa, jedn, minimum)) in enumerate(M.NADPISYWALNE.items()):
        kol[i % 3].number_input(f"{nazwa} [{jedn}]", min_value=minimum, value=float(P0[klucz]), step=0.01 if P0[klucz] < 5 else 1.0,
                                format="%.3f" if P0[klucz] < 5 else "%.1f", key=f"nadp_{klucz}",
                                help=f"Wartość domyślna: {P0[klucz]:g} {jedn} (parametr {klucz}).")
