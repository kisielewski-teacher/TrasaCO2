"""Raport PDF dla klienta (ReportLab, czcionka DejaVu dla polskich znaków)."""
import io
from datetime import date
from xml.sax.saxutils import escape

from .mapa import rysunek_pdf
from .model import uwaga_o_wskazniku, dowozy, CZYNNIK_POMIN, KLASA_AUTO, czynnik_chlodniczy, odpowiedniki, format_ilosci, bocznice, czy_tak, klasa_efektywna, ladunek_kolej, liczba_kierowcow, norma_euro, powrot_pojazdu, paliwo_drogowe, rok_etoll, ostrzezenia, liczba_pl, uzyte_parametry, prad_ladowania, PRAD_DOMYSLNY
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import CondPageBreak, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

_FONTY = [("DejaVu", "DejaVuSans.ttf"), ("DejaVu-B", "DejaVuSans-Bold.ttf")]
_KATALOGI = [str(__import__("pathlib").Path(__file__).parent / "fonts") + "/", "/usr/share/fonts/truetype/dejavu/", "C:/Windows/Fonts/", "/Library/Fonts/"]


def _zarejestruj_fonty():
    for nazwa, plik in _FONTY:
        if nazwa in pdfmetrics.getRegisteredFontNames():
            continue
        for kat in _KATALOGI:
            try:
                pdfmetrics.registerFont(TTFont(nazwa, kat + plik))
                break
            except Exception:
                continue
        else:
            raise RuntimeError(f"Nie znaleziono czcionki {plik}; skopiuj ją do folderu aplikacji i dodaj do _KATALOGI")


def _narzedzia():
    """Style akapitów i funkcja budująca tabele, wspólne dla raportów."""
    _zarejestruj_fonty()
    s = getSampleStyleSheet()
    n = ParagraphStyle("n", parent=s["Normal"], fontName="DejaVu", fontSize=9, leading=12)
    h = ParagraphStyle("h", parent=n, fontName="DejaVu-B", fontSize=12, spaceBefore=8, spaceAfter=4, keepWithNext=1)
    t = ParagraphStyle("t", parent=n, fontName="DejaVu-B", fontSize=16, leading=21, spaceAfter=6)
    m = ParagraphStyle("m", parent=n, fontSize=7, leading=9)

    def tab(dane, szer=None, rozmiar=8, naglowek=True):
        """Tabela z zawijaniem tekstu w komórkach (przy podanych szerokościach); napisy są eskejpowane."""
        if szer:
            zwykly = ParagraphStyle("k", parent=n, fontSize=rozmiar, leading=rozmiar * 1.25)
            gruby = ParagraphStyle("kb", parent=zwykly, fontName="DejaVu-B")
            dane = [[Paragraph(escape(k), gruby if naglowek and i == 0 else zwykly)
                     if isinstance(k, str) and pdfmetrics.stringWidth(k, "DejaVu-B", rozmiar) > s - 12 else k
                     for k, s in zip(wiersz, szer)] for i, wiersz in enumerate(dane)]
        w = Table(dane, colWidths=szer, repeatRows=1 if naglowek else 0)
        styl = [("FONT", (0, 0), (-1, -1), "DejaVu", rozmiar),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP")]
        if naglowek:
            styl += [("FONT", (0, 0), (-1, 0), "DejaVu-B", rozmiar),
                     ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6efe6"))]
        w.setStyle(TableStyle(styl))
        return w
    return n, h, t, m, tab


def _dluga_tabela(tytul, h):
    """Nagłówek tabeli dłuższej niż strona. keepWithNext przenosiłby całość na nową kartkę i zostawiał pustą połowę poprzedniej,
    więc nową stronę wymuszamy tylko wtedy, gdy zostało mało miejsca."""
    return [CondPageBreak(60 * mm), Paragraph(tytul, ParagraphStyle("hd", parent=h, keepWithNext=0))]


def _wybierz_parametry(df_parametry, zlecenia, parametry, trakcja, pelne):
    """(tabela do raportu, liczba wszystkich parametrów). Domyślnie tylko te, z których policzono wynik; bez listy zleceń lub parametrów: wszystkie."""
    if pelne or parametry is None or not zlecenia:
        return df_parametry, len(df_parametry)
    return df_parametry[df_parametry["klucz"].isin(uzyte_parametry(zlecenia, parametry, trakcja))], len(df_parametry)


def _tabela_zrodel(df_parametry, h, m, tab, wszystkich=0):
    """Sekcja „Współczynniki, źródła i założenia” (te same dane co w zakładce Źródła)."""
    wp = [["Parametr", "Wartość", "Źródło / rok", "Założenia", "Status"]]
    for _, r in df_parametry.iterrows():
        wp.append([Paragraph(escape(f"{r['opis']}"), m), Paragraph(escape(f"{str(r['wartosc']).replace('.', ',')} {r['jednostka']}"), m),
                   Paragraph(escape(f"{r['zrodlo']}, {r['rok']}"), m), Paragraph(escape(str(r["zalozenia"])), m),
                   Paragraph(escape(str(r["status"])), m)])
    skrot = []
    if wszystkich > len(df_parametry):
        skrot = [Paragraph(f"Poniżej {len(df_parametry)} z {wszystkich} parametrów modelu: tylko użytych w obliczeniu tego raportu. "
                           "Pełna tabela jest w aplikacji (zakładka „Źródła i walidacja”), można ją też dołączyć do raportu.", m), Spacer(1, 3)]
    return [*_dluga_tabela("Współczynniki, źródła i założenia", h), *skrot,
            tab(wp, [42 * mm, 22 * mm, 50 * mm, 35 * mm, 29 * mm], 7)]


def _nota_o_wskazniku(zlecenia, trakcja, styl):
    uwaga = uwaga_o_wskazniku(zlecenia, trakcja)
    return [Paragraph(uwaga, styl)] if uwaga else []


def _zastrzezenie(df_parametry, styl):
    """Zastrzeżenie na początku raportu: estymacja, nie certyfikat; ostrzeżenie o wartościach przykładowych."""
    akapity = [Paragraph("UWAGA: wyniki są <b>szacunkami</b> opartymi na domyślnych współczynnikach emisji "
                         "(metodyka GLEC Framework / ISO 14083), nie na danych pomiarowych przewoźnika. "
                         "Nie stanowią raportu zgodnego z ISO 14083, certyfikatu emisji ani audytowanego raportu ESG. "
                         "Autor kalkulatora nie ponosi odpowiedzialności za decyzje podjęte wyłącznie na ich podstawie.", styl)]
    przyklady = df_parametry[df_parametry["status"].astype(str).str.upper().str.startswith("PRZYK")]
    if len(przyklady):
        akapity.append(Paragraph("<b>Koszt, czas i dowóz</b> w tym raporcie liczone są z wartości <b>przykładowych</b> "
                                 f"(status PRZYKŁAD, {len(przyklady)} parametrów w tabeli źródeł), a nie ze stawek przewoźnika. "
                                 "Traktuj je jako ilustrację porównania, nie ofertę.", styl))
    return akapity


def _opis_pradu(zlecenie):
    """Dopisek o wskaźniku sieci dla ciężarówki elektrycznej (pusty dla innych paliw)."""
    if paliwo_drogowe(zlecenie) != "Elektryczny":
        return ""
    if prad_ladowania(zlecenie) == PRAD_DOMYSLNY:
        return " (polska sieć, urzędowy wskaźnik CO₂e: szacunek)"
    return " (polska sieć, tylko spalanie wg KOBiZE: dolne oszacowanie)"


_BRAK = {"Lotniczy": "brak lotniska", "Wodny śródlądowy": "brak drogi wodnej", "Morski": "brak portu"}


def _mapa_trasy(zlecenie, trasy, naglowek, maly):
    """Nagłówek, rysunek i podpis mapy (trzymane razem); pusto, gdy nie ma przebiegów."""
    rysunek = trasy and rysunek_pdf(zlecenie.get("skad", ""), zlecenie.get("dokad", ""), trasy.get("droga"), trasy.get("kolej"))
    if not rysunek:
        return []
    return [KeepTogether([Paragraph("Mapa trasy", naglowek), rysunek, Paragraph("Trasy: © autorzy OpenStreetMap. Obrys: Natural Earth.", maly)])]


def raport_pdf(zlecenie, warianty, wyniki_oceny, wagi, trakcja, df_parametry, klient="", walidacja=None, parametry=None, pelne_zrodla=False, mapa=None):
    """Zwraca bajty PDF. mapa: przebiegi {"droga", "kolej"} dla tych miejscowości albo None. wyniki_oceny: {wariant: ocena|None}; walidacja: {wariant: (ref, odchylenie_proc)}."""
    n, h, t, m, tab = _narzedzia()
    df_parametry, wszystkich = _wybierz_parametry(df_parametry, [zlecenie], parametry, trakcja, pelne_zrodla)

    el = [Paragraph("Raport emisji CO₂e i porównania wariantów transportu", t),
          Paragraph(f"Data: {date.today():%d.%m.%Y}" + (f" &nbsp;|&nbsp; Klient: {escape(klient)}" if klient else ""), n),
          *_zastrzezenie(df_parametry, n),
          *_nota_o_wskazniku([zlecenie], trakcja, n),
          Paragraph("Zlecenie", h),
          tab([["Trasa", f"{zlecenie.get('skad', '')} - {zlecenie.get('dokad', '')}"],
               ["Odległość drogowa", f"{liczba_pl(zlecenie['km_drogowe'])} km"],
               ["Masa / objętość", f"{liczba_pl(zlecenie['masa_t'], 2)} t / {liczba_pl(zlecenie.get('objetosc_m3') or 0, 1)} m³"],
               ["Termin dostawy", f"{zlecenie['termin_dni']:g}".replace(".", ",") + " dni" if zlecenie.get("termin_dni") else "brak"],
               ["Trakcja kolejowa", trakcja],
               ["Klasa pojazdu drogowego", klasa_efektywna(zlecenie) + (" (dobrana z masy)" if zlecenie.get("klasa_pojazdu") == KLASA_AUTO else "")],
               ["Paliwo pojazdu drogowego", paliwo_drogowe(zlecenie) + _opis_pradu(zlecenie)],
               ["Norma Euro i stawki e-TOLL", f"{norma_euro(zlecenie)}, stawki {rok_etoll(zlecenie)}"],
               ["Powrót pojazdu", powrot_pojazdu(zlecenie)],
               ["Kierowcy", f"{liczba_kierowcow(zlecenie)} (czas drogowy z przerwami i odpoczynkiem wg rozp. 561/2006)"],
               ["Ładunek na kolei", ladunek_kolej(zlecenie)],
               ["Kontrolowana temperatura", ("tak (+12% CO₂e drogi i kolei wg GLEC; " + ("bez emisji czynnika chłodniczego" if czynnik_chlodniczy(zlecenie) == CZYNNIK_POMIN else "z wyciekiem czynnika " + czynnik_chlodniczy(zlecenie)) + ")") if czy_tak(zlecenie.get("chlodnia")) else "nie"],
               ["Lotnisko / droga wodna / port", "lotnisko: {}, droga wodna: {}, port morski: {}".format(*("tak" if czy_tak(zlecenie.get(k)) else "nie" for k in ("lotnisko", "droga_wodna", "port_morski")))],
               ["Dowóz do terminala", "nadawca: {:.0f} km, odbiorca: {:.0f} km".format(*dowozy(zlecenie, parametry))] if parametry else ["Dowóz do terminala", "domyślny"],
               ["Bocznice kolejowe", "nadawca: {}, odbiorca: {}".format(*("tak" if b else "nie" for b in bocznice(zlecenie)))]],
              [50 * mm, 120 * mm], 9, naglowek=False),
          *_mapa_trasy(zlecenie, mapa, h, m),
          Paragraph("Porównanie wariantów", h)]
    wiersze = [["Wariant", "CO₂e [kg]", "Koszt [PLN]", "Czas [dni]", "Dostępny", "W terminie", "Ocena"]]
    for nazwa, w in warianty.items():
        o = wyniki_oceny.get(nazwa)
        wiersze.append([nazwa, liczba_pl(w['co2_kg'], 1), liczba_pl(w['koszt_pln']), liczba_pl(w['czas_dni'], 1),
                        "tak" if w.get("dostepny", True) else "NIE (" + _BRAK.get(nazwa, "brak bocznicy") + ")", "tak" if w["na_czas"] else "NIE",
                        "-" if o is None else liczba_pl(o, 2)])
    el += [tab(wiersze, [32 * mm, 24 * mm, 22 * mm, 18 * mm, 42 * mm, 20 * mm, 20 * mm]),
           Spacer(1, 4),
           Paragraph(f"Wagi kryteriów: CO₂e {wagi['co2']}, koszt {wagi['koszt']}, czas {wagi['czas']}. "
                     "Ocena (niższa wartość jest lepsza) to znormalizowana średnia ważona (skala logarytmiczna, 0 = najlepszy wariant w danym kryterium) wśród wariantów dostępnych i mieszczących się w terminie.", n)]
    if parametry:
        for uwaga in ostrzezenia(zlecenie, parametry, trakcja):
            el.append(Paragraph(f"<b>Uwaga:</b> {escape(uwaga)}", n))
    ok = {k: v for k, v in wyniki_oceny.items() if v is not None}
    if ok:
        el.append(Paragraph(f"<b>Rekomendacja przy tych wagach: {min(ok, key=ok.get)}</b>", n))
    if ok:
        najl = min(ok, key=ok.get)
        odp = odpowiedniki(warianty[najl]["co2_kg"])
        if odp:
            el.append(Paragraph(f"Co to znaczy w praktyce? Emisja wariantu {najl} to tyle co:", h))
            el.append(tab([[f"{format_ilosci(o['ilosc'])} {o['jednostka']}", o["nazwa"]] for o in odp], [45 * mm, 125 * mm], 9, naglowek=False))
            el.append(Paragraph("Przeliczenia orientacyjne (UK Defra 2026, KOBiZE 2024; drzewa: wartość do weryfikacji, zakres 10-40 kg CO₂ rocznie).", m))
    if walidacja:
        el.append(Paragraph("Walidacja względem kalkulatora referencyjnego", h))
        el.append(tab([["Wariant", "Wynik referencyjny [kg CO₂e]", "Odchylenie"]] +
                      [[k, liczba_pl(r, 1), f"{liczba_pl(d, 1, True)}%"] for k, (r, d) in walidacja.items()], [40 * mm, 60 * mm, 40 * mm], 9))
    el += _tabela_zrodel(df_parametry, h, m, tab, wszystkich)
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
                      topMargin=15 * mm, bottomMargin=15 * mm).build(el)
    return buf.getvalue()


def _suma_wiersz(nazwa, baza, scen, format_):
    roznica = scen - baza
    proc = f"{liczba_pl(roznica / baza * 100, 1, True)}%" if baza else "-"
    return [nazwa, format_(baza), format_(scen), format_(roznica, True), proc]


def raport_zbiorczy_pdf(sc, zmieniono, cel, min_km, trasy, trakcja, wagi, df_parametry, parametry=None, klient="", wyniki=None, pelne_zrodla=False):
    """Raport zbiorczy scenariusza „co by było, gdybyśmy zmienili środek transportu”.
    sc, zmieniono: wynik model.scenariusz; wyniki: tabela z model.przetworz_csv (dla ostrzeżeń o krótkich trasach)."""
    n, h, t, m, tab = _narzedzia()
    zlecenia = wyniki.to_dict("records") if wyniki is not None else None
    df_parametry, wszystkich = _wybierz_parametry(df_parametry, zlecenia, parametry, trakcja, pelne_zrodla)
    par = lambda tekst, st=m: Paragraph(escape(str(tekst)), st)  # noqa: E731  teksty od użytkownika zawsze eskejpowane
    el = [Paragraph("Raport zbiorczy: scenariusz zmiany środka transportu", t),
          Paragraph(f"Data: {date.today():%d.%m.%Y}" + (f" &nbsp;|&nbsp; Klient: {escape(klient)}" if klient else ""), n),
          *_zastrzezenie(df_parametry, n),
          *_nota_o_wskazniku(zlecenia or [], trakcja, n),
          Paragraph("Założenia scenariusza", h),
          tab([["Zmiana środka transportu na", cel],
               ["Tylko trasy od", f"{liczba_pl(min_km)} km"],
               ["Tylko wybrane trasy", ", ".join(trasy) if trasy else "wszystkie"],
               ["Trakcja kolejowa", trakcja],
               ["Wagi kryteriów", f"CO₂e {wagi['co2']}, koszt {wagi['koszt']}, czas {wagi['czas']}"]],
              [55 * mm, 115 * mm], 9, naglowek=False),
          Paragraph(f"Zmieniono {zmieniono} z {len(sc)} zleceń; pozostałe nie spełniały filtrów, terminu lub warunku "
                    "dostępności wariantu (np. bocznica dla kolei).", n),
          Paragraph("Podsumowanie", h)]
    s = sc[["co2_baza", "co2_scen", "koszt_baza", "koszt_scen", "czas_baza", "czas_scen"]].sum()
    fmt = lambda f: (lambda v, znak=False: liczba_pl(v, f, znak))  # noqa: E731
    el.append(tab([["Wskaźnik", "Stan obecny", "Scenariusz", "Różnica", "Różnica %"],
                   _suma_wiersz("CO₂e [kg]", s.co2_baza, s.co2_scen, fmt(0)),
                   _suma_wiersz("Koszt [PLN]", s.koszt_baza, s.koszt_scen, fmt(0)),
                   _suma_wiersz("Łączny czas [dni]", s.czas_baza, s.czas_scen, fmt(1))],
                  [45 * mm, 30 * mm, 30 * mm, 30 * mm, 30 * mm], 9))
    el += _dluga_tabela("Zlecenia", h)
    wiersze = [["ID", "Trasa", "Obecnie", "Scenariusz", "CO₂e [kg]", "Koszt [PLN]", "Czas [dni]"]]
    for _, r in sc.iterrows():
        zmiana = r["baza"] != r["scenariusz"]
        para = lambda pole, f=0: par(f"{liczba_pl(r[pole + '_baza'], f)} → {liczba_pl(r[pole + '_scen'], f)}")  # noqa: E731, B023
        wiersze.append([par(r["id"]), par(r["trasa"]), par(r["baza"]), par(r["scenariusz"] + ("" if zmiana else " (bez zmian)")),
                        para("co2"), para("koszt"), para("czas", 1)])
    el.append(tab(wiersze, [18 * mm, 36 * mm, 24 * mm, 28 * mm, 26 * mm, 26 * mm, 20 * mm], 7))
    if wyniki is not None and "ostrzezenie" in wyniki.columns:
        uwagi = wyniki[wyniki["ostrzezenie"].astype(str).str.len() > 0]
        if len(uwagi):
            el += _dluga_tabela("Ostrzeżenia", h)
            el.append(tab([["ID", "Trasa", "Uwaga"]] + [[par(r["id"]), par(f"{r['skad']} - {r['dokad']}"), par(r["ostrzezenie"])]
                                                       for _, r in uwagi.iterrows()], [18 * mm, 40 * mm, 120 * mm], 7))
    el += _tabela_zrodel(df_parametry, h, m, tab, wszystkich)
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
                      topMargin=15 * mm, bottomMargin=15 * mm).build(el)
    return buf.getvalue()


def _t(kg):
    """kg CO2e jako tony z polskim przecinkiem."""
    return f"{kg / 1000:,.2f}".replace(",", " ").replace(".", ",")


_ENERGIA_KOLEI = {
    "elektryczna": "Dla kolei elektrycznej przyjęto średni miks energii elektrycznej UE wg GLEC.",
    "elektryczna (Polska)": "Dla kolei elektrycznej przyjęto polski wskaźnik KOBiZE (CO₂ ze spalania, bez emisji upstream), więc emisje mogą być niedoszacowane.",
    "elektryczna (Polska, CO₂e)": "Dla kolei elektrycznej przyjęto polski urzędowy wskaźnik emisji CO₂e (Dz.U. 2024 poz. 1439); jest to szacunek, bo akt nie określa zakresu wskaźnika.",
    "spalinowa": "Dla kolei przyjęto trakcję spalinową (olej napędowy) wg GLEC.",
}


def szablon_esg_md(sc, wyniki, trakcja, df_parametry, klient=""):
    """Szkic fragmentu sprawozdania ESG: zakres 3, kategoria 4 (transport i dystrybucja w górę łańcucha, GHG Protocol).
    sc: wynik model.scenariusz; wyniki: tabela z model.przetworz_csv (masa i km do tonokilometrów drogowych).
    Pola do wpisania przez klienta są w nawiasach kwadratowych; tekst nie twierdzi zgodności z ISO 14083."""
    tkm = float((wyniki["masa_t"] * wyniki["km_drogowe"]).sum()) if wyniki is not None and len(wyniki) else 0.0
    baza, scen = float(sc["co2_baza"].sum()), float(sc["co2_scen"].sum())
    nazwa = klient.strip() or "[nazwa organizacji]"
    wiersze = [f"| {w} | {int((sc['baza'] == w).sum())} | {_t(sc.loc[sc['baza'] == w, 'co2_baza'].sum())} "
               f"| {int((sc['scenariusz'] == w).sum())} | {_t(sc.loc[sc['scenariusz'] == w, 'co2_scen'].sum())} |"
               for w in sorted(set(sc["baza"]) | set(sc["scenariusz"]))]
    tkm_txt = f"{tkm:,.0f}".replace(",", " ")
    intens = f"{baza / tkm:.3f}".replace(".", ",") if tkm else "brak danych"
    zmiana = f"{(scen - baza) / baza * 100:+.1f}%".replace(".", ",") if baza else "-"
    statusy = df_parametry["status"].astype(str).str.split().str[0].value_counts()
    st_txt = ", ".join(f"{k}: {v}" for k, v in statusy.items())
    # Przy kolei „elektryczna (Polska)” mówi o tym już opis trakcji; tu zostaje przypadek ciężarówki elektrycznej.
    uwaga = uwaga_o_wskazniku(wyniki.to_dict("records") if wyniki is not None else [], trakcja) if trakcja != "elektryczna (Polska)" else None
    return "\n".join([
        f"# {nazwa}: emisje zakresu 3, kategoria 4 (transport i dystrybucja w górę łańcucha wartości)", "",
        f"Okres raportowania: [od – do]. Data opracowania: {date.today():%d.%m.%Y}. Osoba odpowiedzialna: [imię i nazwisko].", "",
        "## Wynik", "",
        f"Emisje z transportu zleceń objętych analizą wyniosły **{_t(baza)} t CO₂e** (stan obecny). "
        f"Praca przewozowa, liczona jako masa razy odległość drogowa, to {tkm_txt} tkm"
        f", a intensywność {intens} kg CO₂e/tkm. Dla scenariusza zmiany środka transportu: **{_t(scen)} t CO₂e** ({zmiana}).", "",
        "| Środek transportu | Zlecenia (obecnie) | t CO₂e (obecnie) | Zlecenia (scenariusz) | t CO₂e (scenariusz) |",
        "| --- | ---: | ---: | ---: | ---: |", *wiersze, "",
        "## Metodyka", "",
        "Emisje obliczono z pracy przewozowej (tonokilometry) i współczynników emisji dla ścieżki od źródła do koła (WTW) "
        f"wg GLEC Framework v3.1 (Module 2). Trakcja kolejowa: {trakcja}. {_ENERGIA_KOLEI.get(trakcja, '')} Kategoria 4 obejmuje transport opłacany przez organizację; transport opłacany przez dostawców należy do kategorii 9 lub do ich rozliczeń.", "",
        "## Jakość danych i ograniczenia", "",
        f"- Statusy parametrów modelu (liczba): {st_txt}. Parametry ze statusem PRZYKŁAD (koszty, prędkości) nie wpływają na emisje, ale wpływają na ocenę wariantów.",
        "- Odległości pochodzą z map (OpenStreetMap) albo z danych zlecenia; to nie są odległości faktycznie przejechane.",
        "- Wynik jest szacunkiem, a nie certyfikowanym pomiarem; nie zastępuje danych pierwotnych przewoźników.",
        *([f"- {uwaga}"] if uwaga else []),
        "- [Wpisz, czy dane pochodzą od przewoźników (dane pierwotne) czy z wartości domyślnych, oraz jaki udział zleceń objęto analizą.]", "",
        "## Do uzupełnienia przez organizację", "",
        "- [Granica organizacyjna i okres]", "- [Wybrana metoda konsolidacji]", "- [Emisje poza zakresem analizy, np. magazynowanie]",
        "- [Cele redukcyjne i działania na kolejny rok]", ""])


def _w(tekst):
    """Tekst bezpieczny w XML dokumentu Word (znaki sterujące usunięte, &, <, > zakodowane)."""
    return escape("".join(c for c in str(tekst) if c in "\t\n\r" or ord(c) >= 32))


def _runy(tekst, rozmiar=None, pogrubienie=False):
    """Fragmenty akapitu: **pogrubienie** z markdownu staje się pogrubionym runem."""
    wynik = []
    for i, kawalek in enumerate(tekst.split("**")):
        if not kawalek:
            continue
        pr = ("<w:b/>" if pogrubienie or i % 2 else "") + (f'<w:sz w:val="{rozmiar}"/>' if rozmiar else "")
        wynik.append(f'<w:r><w:rPr>{pr}</w:rPr><w:t xml:space="preserve">{_w(kawalek)}</w:t></w:r>')
    return "".join(wynik)


def markdown_do_docx(md):
    """Zamienia szkic ESG (nagłówki #/##, punkty -, tabele |, **pogrubienie**) na plik Word (.docx) bez dodatkowych bibliotek.
    Zwraca bajty. Formatowanie jest bezpośrednie (bez pliku stylów), więc dokument otwiera się w Wordzie i LibreOffice."""
    import zipfile
    cialo, tabela, do_prawej = [], [], set()   # do_prawej: numery kolumn z separatorem „---:”

    def zrzuc_tabele():
        if not tabela:
            return
        wiersze = []
        for nr, kom in enumerate(tabela):
            tlo = '<w:shd w:val="clear" w:color="auto" w:fill="E6EFE6"/>' if nr == 0 else ""
            komorki = "".join(
                f'<w:tc><w:tcPr><w:tcW w:w="0" w:type="auto"/>{tlo}</w:tcPr><w:p><w:pPr><w:spacing w:before="40" w:after="40"/>'
                + ('<w:jc w:val="right"/>' if i in do_prawej else "") + f'</w:pPr>{_runy(k, pogrubienie=nr == 0)}</w:p></w:tc>'
                for i, k in enumerate(kom))
            naglowek = "<w:trPr><w:tblHeader/></w:trPr>" if nr == 0 else ""
            wiersze.append(f"<w:tr>{naglowek}{komorki}</w:tr>")
        obramowanie = "".join(f'<w:{b} w:val="single" w:sz="4" w:space="0" w:color="808080"/>' for b in ("top", "left", "bottom", "right", "insideH", "insideV"))
        cialo.append(f'<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders>{obramowanie}</w:tblBorders><w:tblCellMar><w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr>{"".join(wiersze)}</w:tbl><w:p/>')
        tabela.clear()
        do_prawej.clear()

    for linia in md.splitlines():
        if linia.startswith("|"):
            kom = [k.strip() for k in linia.strip().strip("|").split("|")]
            if not all(set(k) <= set("-: ") for k in kom):
                tabela.append(kom)
            else:   # wiersz „| --- |” to tylko separator i wyrównanie kolumn
                do_prawej.update(i for i, k in enumerate(kom) if k.endswith(":"))
            continue
        zrzuc_tabele()
        if not linia.strip():
            continue
        if linia.startswith("# "):
            cialo.append(f'<w:p><w:pPr><w:spacing w:after="200"/></w:pPr>{_runy(linia[2:], 36, True)}</w:p>')
        elif linia.startswith("## "):
            cialo.append(f'<w:p><w:pPr><w:spacing w:before="240" w:after="120"/></w:pPr>{_runy(linia[3:], 28, True)}</w:p>')
        elif linia.startswith("- "):
            cialo.append(f'<w:p><w:pPr><w:spacing w:after="40"/><w:ind w:left="360" w:hanging="260"/></w:pPr>{_runy("• " + linia[2:])}</w:p>')
        else:
            cialo.append(f"<w:p>{_runy(linia)}</w:p>")
    zrzuc_tabele()
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    dokument = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {ns}><w:body>{"".join(cialo)}'
                '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>')
    typy = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", typy)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", dokument)
    return buf.getvalue()


def markdown_do_pdf(md, tytul=None):
    """Prosty PDF z markdownu (nagłówki #/##, punkty -, listy 1., akapity, **pogrubienie**). Zwraca bajty. Treść jest eskejpowana."""
    import re
    n, h, t, m, tab = _narzedzia()
    pogr = lambda tekst: re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(tekst))  # noqa: E731
    el = []
    for linia in md.splitlines():
        if not linia.strip():
            continue
        if linia.startswith("# "):
            el.append(Paragraph(escape(tytul or linia[2:]), t))
            continue
        if linia.startswith("## "):
            el.append(Paragraph(escape(linia[3:]), h))
            continue   # bez odstępu po nagłówku, żeby keepWithNext trzymał go z następnym akapitem
        if linia.startswith("- "):
            el.append(Paragraph("• " + pogr(linia[2:]), ParagraphStyle("p", parent=n, leftIndent=12, firstLineIndent=-8)))
        elif re.match(r"\d+\. ", linia):
            el.append(Paragraph(pogr(linia), ParagraphStyle("l", parent=n, leftIndent=14, firstLineIndent=-10)))
        else:
            el.append(Paragraph(pogr(linia), n))
        el.append(Spacer(1, 3))
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=15 * mm, bottomMargin=15 * mm).build(el)
    return buf.getvalue()
