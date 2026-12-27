"""Model obliczeń: CO2, koszt i czas dla wariantów transportu. Wszystkie liczby pochodzą z data/parametry.csv."""
import io
import math
from pathlib import Path

import pandas as pd

DANE = Path(__file__).parent / "data" / "parametry.csv"
WARIANTY = ["Drogowy", "Kolejowy", "Kolej z dowozem", "Intermodalny", "Lotniczy", "Wodny śródlądowy", "Morski"]
# Rodzaje trakcji kolejowej i odpowiadające im parametry (nieznana nazwa to błąd, a nie cichy diesel)
TRAKCJA_DOMYSLNA = "elektryczna (Polska, CO₂e)"   # polski miks: łatwiej go obronić w Polsce niż średnią UE
TRAKCJE = {"elektryczna": "co2_rail_electric", "elektryczna (Polska)": "co2_rail_electric_pl",
           "elektryczna (Polska, CO₂e)": "co2_rail_electric_pl_co2e", "spalinowa": "co2_rail_diesel"}
# W wariancie intermodalnym kolej wozi kontenery: GLEC v3.1 podaje dla nich osobne, niższe wartości niż średnia.
TRAKCJE_KONTENER = {"elektryczna": "co2_rail_electric_kontener", "elektryczna (Polska)": "co2_rail_electric_pl_kontener",
                    "elektryczna (Polska, CO₂e)": "co2_rail_electric_pl_co2e_kontener",
                    "spalinowa": "co2_rail_diesel_kontener"}
# Rodzaj ładunku na kolei w wariantach „Kolejowy” i „Kolej z dowozem” (w „Intermodalny” zawsze kontener).
# Średni i kontener mają parametry w parametry.csv, pozostałe rodzaje (GLEC Table 4 i 5) w data/kolej_ladunki.csv:
# z tego pliku przy wczytaniu powstają parametry co2_rail_<rodzaj>_<electric|electric_pl|diesel>.
LADUNEK_SREDNI, LADUNEK_KONTENER = "Średni (drobnicowy)", "Kontener"
DANE_LADUNKI = DANE.with_name("kolej_ladunki.csv")
LADUNKI_DODATKOWE = pd.read_csv(DANE_LADUNKI, dtype={"slug": str})
LADUNKI_KOLEJ = [LADUNEK_SREDNI, LADUNEK_KONTENER, *LADUNKI_DODATKOWE["nazwa"]]
_SLUG_LADUNKU = dict(zip(LADUNKI_DODATKOWE["nazwa"], LADUNKI_DODATKOWE["slug"]))
_SUFIKS_TRAKCJI = {"elektryczna": "electric", "elektryczna (Polska)": "electric_pl",
                  "elektryczna (Polska, CO₂e)": "electric_pl_co2e", "spalinowa": "diesel"}
# Polski miks: część „wytwarzanie” energii skalowana proporcją wskaźnika KOBiZE (odbiorcy końcowi, 2024) do średniej UE z GLEC Module 1.
KOBIZE_PL_KG_MWH, GLEC_UE_G_KWH = 553.0, 356.4
# Urzędowy wskaźnik emisji gazów cieplarnianych dla energii elektrycznej w 2025 r.: 171,3 gCO2eq/MJ (rozp. MKiŚ z 24.09.2024, Dz.U. 2024 poz. 1439) = 616,68 kg/MWh.
ROZPORZADZENIE_PL_G_MJ = 171.3
PL_CO2E_KG_MWH = ROZPORZADZENIE_PL_G_MJ * 3.6
# Klasy pojazdu drogowego (GLEC v3.1 Table 8, diesel, średni ładunek) -> klucz parametru. Pierwsza jest domyślna.
KLASA_DOMYSLNA = "Zestaw 34–40 t"
KLASY_POJAZDU = {KLASA_DOMYSLNA: "co2_road", "Zestaw do 34 t": "co2_road_artic_do34", "Sztywna 26–32 t": "co2_road_rigid_26_32",
                 "Sztywna 20–26 t": "co2_road_rigid_20_26", "Sztywna 12–20 t": "co2_road_rigid_12_20",
                 "Sztywna 7,5–12 t": "co2_road_rigid_7_12", "Sztywna 3,5–7,5 t": "co2_road_rigid_3_7"}
# Automatyczny dobór klasy z masy zlecenia: najmniejsza klasa, której orientacyjna ładowność (t) wystarcza na całą masę.
# Ładowności to przybliżenie inżynierskie (DMC minus masa własna pojazdu), a nie dane z GLEC: do weryfikacji z przewoźnikiem.
KLASA_AUTO = "Automatycznie z masy"
KLASY_DOSTEPNE = [*KLASY_POJAZDU, KLASA_AUTO]
LADOWNOSC_KLASY_T = [(3.0, "Sztywna 3,5–7,5 t"), (6.0, "Sztywna 7,5–12 t"), (11.0, "Sztywna 12–20 t"),
                     (15.0, "Sztywna 20–26 t"), (20.0, "Sztywna 26–32 t"), (24.0, "Zestaw do 34 t")]


# Paliwo/napęd pojazdu drogowego. Diesel: współczynniki WTW z Table 8. Elektryczny: zużycie energii z Table 11 (kWh/tkm) razy polski
# wskaźnik sieci (`wsp_siec_pl`), czyli tylko CO2 ze spalania w elektrowniach (dolne oszacowanie). Koszt i prędkość bez zmian.
PALIWO_DOMYSLNE = "Diesel"
# CNG i LNG: wartość wprost z GLEC Table 8 (klucz „<klasa>_cng/_lng”), o ile tabela ją podaje. Dla pozostałych klas: diesel tej klasy razy
# proporcja gaz/diesel z GLEC dla zestawu 34–40 t (szacunek). HVO (paliwo zamienne): diesel razy stosunek WTW z Defra 2026. Koszt i czas bez zmian.
PALIWA_GAZOWE = ("CNG", "LNG")
PALIWA = [PALIWO_DOMYSLNE, "Elektryczny", *PALIWA_GAZOWE, "HVO"]
ZUZYCIE_ELEKTRYCZNE = {"Zestaw 34–40 t": "kwh_road_el_26_40", "Zestaw do 34 t": "kwh_road_el_26_40", "Sztywna 26–32 t": "kwh_road_el_26_40",
                       "Sztywna 20–26 t": "kwh_road_el_20_26", "Sztywna 12–20 t": "kwh_road_el_12_20",
                       "Sztywna 7,5–12 t": "kwh_road_el_7_12", "Sztywna 3,5–7,5 t": "kwh_road_el_3_7"}


MNOZNIK_KOSZTU = {"Zestaw do 34 t": "mnoznik_koszt_artic_do34", "Sztywna 26–32 t": "mnoznik_koszt_rigid_26_32",
                  "Sztywna 20–26 t": "mnoznik_koszt_rigid_20_26", "Sztywna 12–20 t": "mnoznik_koszt_rigid_12_20",
                  "Sztywna 7,5–12 t": "mnoznik_koszt_rigid_7_12", "Sztywna 3,5–7,5 t": "mnoznik_koszt_rigid_3_7"}
KIEROWCY = [1, 2]   # jeden kierowca (przerwy i dobowy odpoczynek) albo załoga dwuosobowa (jazda na zmianę)


def liczba_kierowcow(zlecenie):
    """Liczba kierowców (puste = 1). ValueError dla innej niż 1 lub 2."""
    v = zlecenie.get("kierowcy")
    if v is None or v == "" or (not isinstance(v, str) and pd.isna(v)):
        return 1
    try:
        n = int(float(str(v).strip()))
    except ValueError:
        n = None
    if n not in KIEROWCY:
        raise ValueError(f"Nieznana liczba kierowców: {v!r} (dozwolone: {', '.join(map(str, KIEROWCY))})")
    return n


def czas_drogowy_h(km, kierowcy, P):
    """Czas przewozu drogowego [h] z przerwami i odpoczynkiem kierowców (rozp. (WE) 561/2006).
    Jeden kierowca: przerwa 45 min po 4,5 h jazdy i 11 h odpoczynku po 9 h jazdy. Załoga: jazda na zmianę bez przerw,
    odpoczynek `odpoczynek_zalogi_h` po 2 x 9 h jazdy (uproszczenie)."""
    jazda = km / P["predkosc_jazdy_road"]
    dzien = P["jazda_dzien_h"] * (2 if kierowcy == 2 else 1)
    dni = max(1, math.ceil(round(jazda / dzien, 9)))
    odpoczynki = dni - 1
    if kierowcy == 2:
        return jazda + odpoczynki * P["odpoczynek_zalogi_h"]
    reszta = jazda - dzien * odpoczynki   # jazda ostatniego dnia, (0, dzien]
    przerwy = odpoczynki * (math.ceil(round(dzien / P["jazda_do_przerwy_h"], 9)) - 1) + max(0, math.ceil(round(reszta / P["jazda_do_przerwy_h"], 9)) - 1)
    return jazda + przerwy * P["przerwa_kierowcy_h"] + odpoczynki * P["odpoczynek_dzienny_h"]


# Opłata e-TOLL (pojazdy powyżej 3,5 t): stawki z data/etoll_<rok>.csv zależą od klasy masy (do 12 t / od 12 t), normy Euro
# i kategorii drogi (A i S / GP i G). Opłata jest od pojazdu i kilometra, więc liczba pojazdów wynika z masy i ładowności klasy.
EURO_DOMYSLNE = "EURO 5 lub nowsza (w tym VI)"
EURO = {"max EURO 2": "e2", "EURO 3": "e3", "EURO 4": "e4", EURO_DOMYSLNE: "e5"}
# Tabele stawek z obwieszczeń Ministra Infrastruktury: 2026 (M.P. 2025 poz. 1244) i 2027 (M.P. 2026 poz. 1185). Domyślnie najnowszy rok.
ETOLL_ZRODLA = {2026: ("Obwieszczenie Ministra Infrastruktury z 3 grudnia 2025 r., Monitor Polski 2025 poz. 1244 (załączniki 1 i 2), stawki na rok 2026",
                       "http://monitorpolski.gov.pl/M2025000124401.pdf"),
                2027: ("Obwieszczenie Ministra Infrastruktury z 24 listopada 2026 r., Monitor Polski 2026 poz. 1185 (załączniki 1 i 2), stawki na rok 2027",
                       "http://monitorpolski.gov.pl/M2026000118501.pdf")}
ETOLL_LATA = sorted(ETOLL_ZRODLA)
ETOLL_ROK_DOMYSLNY = ETOLL_LATA[-1]
ETOLL = pd.concat([pd.read_csv(DANE.with_name(f"etoll_{rok}.csv"), dtype={"masa": str, "euro": str}).assign(rok=rok) for rok in ETOLL_LATA], ignore_index=True)
KLASY_DO_12_T = {"Sztywna 3,5–7,5 t", "Sztywna 7,5–12 t"}   # pozostałe klasy to pojazdy od 12 t DMC (granica 12 t jest przybliżeniem)
LADOWNOSC_POJAZDU_T = {"Sztywna 3,5–7,5 t": 3.0, "Sztywna 7,5–12 t": 6.0, "Sztywna 12–20 t": 11.0, "Sztywna 20–26 t": 15.0,
                       "Sztywna 26–32 t": 20.0, "Zestaw do 34 t": 24.0, "Zestaw 34–40 t": 24.0}
# Mnożnik kosztu przewozu drogowego względem zestawu 34–40 t (koszt_road) per klasa; zestaw 34–40 t = 1.


def klasa_z_masy(masa_t):
    """Klasa pojazdu dobrana z masy zlecenia (ponad 24 t: zestaw 34–40 t; masy większe niż jeden pojazd nie zmieniają klasy)."""
    return next((k for ladownosc, k in LADOWNOSC_KLASY_T if masa_t <= ladownosc), KLASA_DOMYSLNA)


def klasa_efektywna(zlecenie):
    """Klasa pojazdu użyta w obliczeniach (po rozwiązaniu „automatycznie z masy” i pustego pola na domyślną). ValueError dla nieznanej."""
    klasa = zlecenie.get("klasa_pojazdu")
    klasa = KLASA_DOMYSLNA if klasa is None or klasa == "" or (not isinstance(klasa, str) and pd.isna(klasa)) else str(klasa).strip()
    if klasa == KLASA_AUTO:
        return klasa_z_masy(float(zlecenie["masa_t"]))
    if klasa not in KLASY_POJAZDU:
        raise ValueError(f"Nieznana klasa pojazdu: {klasa!r} (dozwolone: {', '.join(KLASY_DOSTEPNE)})")
    return klasa


def paliwo_drogowe(zlecenie):
    """Paliwo/napęd pojazdu drogowego (puste = diesel). ValueError dla nieznanego."""
    v = zlecenie.get("paliwo_drogowe")
    v = PALIWO_DOMYSLNE if v is None or v == "" or (not isinstance(v, str) and pd.isna(v)) else str(v).strip()
    if v not in PALIWA:
        raise ValueError(f"Nieznane paliwo drogowe: {v!r} (dozwolone: {', '.join(PALIWA)})")
    return v


# Prąd do ładowania ciężarówki elektrycznej: domyślnie ta sama miara co dla kolei (urzędowy CO2e), do wyboru samo spalanie wg KOBiZE.
PRADY = {"Polska, CO₂e (rozporządzenie)": "wsp_siec_pl_co2e", "Polska, tylko spalanie (KOBiZE)": "wsp_siec_pl"}
PRAD_DOMYSLNY = next(iter(PRADY))


def prad_ladowania(zlecenie):
    return _wybor(zlecenie, "prad_ladowania", PRADY, PRAD_DOMYSLNY, "prąd do ładowania")


def wspolczynnik_drogi(zlecenie, P):
    """Współczynnik CO2 transportu drogowego [kgCO2e/tkm] dla klasy pojazdu i paliwa zlecenia (bez podwyżki za chłodnię)."""
    klasa = klasa_efektywna(zlecenie)
    if paliwo_drogowe(zlecenie) == "Elektryczny":
        return P[ZUZYCIE_ELEKTRYCZNE[klasa]] * P[PRADY[prad_ladowania(zlecenie)]]
    wsp = P[KLASY_POJAZDU[klasa]]
    paliwo = paliwo_drogowe(zlecenie)
    if paliwo in PALIWA_GAZOWE:
        f = paliwo.lower()
        z_tabeli = f"{KLASY_POJAZDU[klasa]}_{f}"
        if z_tabeli in P:
            return P[z_tabeli]
        wsp *= P[f"co2_road_{f}"] / P["co2_road"]
    elif paliwo == "HVO":
        wsp *= P["wsp_paliwo_hvo"]
    return wsp


# Powrót pojazdu: domyślnie koszt pustych przebiegów jest już w stawce przewoźnika (koszt_road). Opcja „Pusty powrót doliczony”
# dolicza kilometry powrotu bez ładunku (koszt_pusty_km + opłata e-TOLL, od pojazdu) na każdym odcinku drogowym. CO2 się nie zmienia,
# bo współczynniki GLEC zawierają już średni udział pustych przebiegów.
POWROT_WLICZONY, POWROT_PUSTY = "Wliczony w stawkę przewoźnika", "Pusty powrót doliczony"
POWROTY = [POWROT_WLICZONY, POWROT_PUSTY]


def powrot_pojazdu(zlecenie):
    """Sposób rozliczenia powrotu pojazdu (puste = wliczony w stawkę). ValueError dla nieznanego."""
    return _wybor(zlecenie, "powrot_pojazdu", {p: None for p in POWROTY}, POWROT_WLICZONY, "sposób rozliczenia powrotu pojazdu")


def dowozy(zlecenie, P):
    """(dowóz po stronie nadawcy, po stronie odbiorcy) do terminala w km. Puste pole = domyślny `dowoz_km`; 0 oznacza terminal na miejscu.
    ValueError dla wartości ujemnej, nieskończonej lub nie będącej liczbą."""
    def strona(klucz):
        v = zlecenie.get(klucz)
        if v is None or v == "" or (not isinstance(v, str) and pd.isna(v)):
            return float(P["dowoz_km"])
        try:
            x = float(v)
        except (TypeError, ValueError):
            x = float("nan")
        if not math.isfinite(x) or x < 0:
            raise ValueError(f"Nieprawidłowy dowóz do terminala ({klucz}): {v!r} (liczba km, nie mniejsza od zera)")
        return x
    return strona("dowoz_nadawca_km"), strona("dowoz_odbiorca_km")


def norma_euro(zlecenie):
    """Norma Euro pojazdu drogowego (puste = EURO 5 lub nowsza). ValueError dla nieznanej. Wpływa tylko na opłatę e-TOLL."""
    return _wybor(zlecenie, "norma_euro", EURO, EURO_DOMYSLNE, "rodzaj normy Euro")


def rok_etoll(zlecenie):
    """Rok stawek e-TOLL (puste = najnowszy). ValueError dla roku bez tabeli."""
    v = zlecenie.get("rok_etoll")
    if v is None or v == "" or (not isinstance(v, str) and pd.isna(v)):
        return ETOLL_ROK_DOMYSLNY
    try:
        rok = int(float(str(v).strip()))
    except ValueError:
        rok = None
    if rok not in ETOLL_ZRODLA:
        raise ValueError(f"Nieznany rok stawek e-TOLL: {v!r} (dozwolone: {', '.join(map(str, ETOLL_LATA))})")
    return rok


def oplata_za_km(zlecenie, P):
    """Opłata e-TOLL za 1 km jednego pojazdu [zł], uśredniona po udziałach dróg płatnych (`udzial_drog_as`, `udzial_drog_gpg`)."""
    m = "do12" if klasa_efektywna(zlecenie) in KLASY_DO_12_T else "od12"
    e = EURO[norma_euro(zlecenie)]
    r = rok_etoll(zlecenie)
    return P["udzial_drog_as"] * P[f"etoll_{r}_{m}_{e}_as"] + P["udzial_drog_gpg"] * P[f"etoll_{r}_{m}_{e}_gpg"]


def liczba_pojazdow(zlecenie, rozl_t):
    """Liczba pojazdów potrzebnych do przewozu masy rozliczeniowej (z orientacyjnej ładowności klasy)."""
    return max(1, math.ceil(rozl_t / LADOWNOSC_POJAZDU_T[klasa_efektywna(zlecenie)]))


def ladunek_kolej(zlecenie):
    """Rodzaj ładunku na kolei (puste pole = średni). ValueError dla nieznanego."""
    v = zlecenie.get("ladunek_kolej")
    v = LADUNEK_SREDNI if v is None or v == "" or (not isinstance(v, str) and pd.isna(v)) else str(v).strip()
    if v not in LADUNKI_KOLEJ:
        raise ValueError(f"Nieznany rodzaj ładunku na kolei: {v!r} (dozwolone: {', '.join(LADUNKI_KOLEJ)})")
    return v


# Typy statków (GLEC Table 2, s. 94) i rodzaje przewozu lotniczego (Table 1, s. 93) -> klucze współczynników w parametry.csv.
STATEK_DOMYSLNY = "Statek motorowy 85–110 m"
STATKI = {"Statek motorowy do 50 m": "co2_water_statek_do50", "Statek motorowy 50–80 m": "co2_water_statek_50_80",
          STATEK_DOMYSLNY: "co2_water", "Statek motorowy 135 m": "co2_water_statek_135",
          "Zestaw sprzężony 163–185 m": "co2_water_zestaw_sprzezony", "Tankowiec": "co2_water_tankowiec",
          "Kontenerowiec 110 m": "co2_water_kontenerowiec_110", "Kontenerowiec 135 m": "co2_water_kontenerowiec_135"}
LOT_DOMYSLNY = "Nieznany (średnia)"
LOTY = {LOT_DOMYSLNY: "co2_air", "Frachtowiec": "co2_air_frachtowiec", "Ładunek w luku pasażerskim": "co2_air_luk"}


STATEK_MORSKI_DOMYSLNY = "Kontenerowiec (średnia branży)"
STATKI_MORSKIE = {STATEK_MORSKI_DOMYSLNY: None, "Masowiec do 10 tys. dwt": "co2_sea_masowiec_0_9999", "Masowiec 10–35 tys. dwt": "co2_sea_masowiec_10000_34999",
                  "Masowiec 35–60 tys. dwt": "co2_sea_masowiec_35000_59999", "Masowiec 60–100 tys. dwt": "co2_sea_masowiec_60000_99999",
                  "Masowiec 100–200 tys. dwt": "co2_sea_masowiec_100000_199999", "Masowiec powyżej 200 tys. dwt": "co2_sea_masowiec_200000_plus"}


def statek_morski(zlecenie):
    """Rodzaj statku morskiego (puste = kontenerowiec). ValueError dla nieznanego."""
    return _wybor(zlecenie, "statek_morski", STATKI_MORSKIE, STATEK_MORSKI_DOMYSLNY, "rodzaj statku morskiego")


def _wybor(zlecenie, pole, slownik, domyslny, opis):
    v = zlecenie.get(pole)
    v = domyslny if v is None or v == "" or (not isinstance(v, str) and pd.isna(v)) else str(v).strip()
    if v not in slownik:
        raise ValueError(f"Nieznany {opis}: {v!r} (dozwolone: {', '.join(slownik)})")
    return v


CZYNNIK_POMIN = "Pomiń (tylko +12% CO₂e)"
CZYNNIKI = {CZYNNIK_POMIN: None, "R-404A": "gwp_r404a", "R-452A": "gwp_r452a", "R-449A": "gwp_r449a",
            "R-448A": "gwp_r448a", "R-134a": "gwp_r134a", "R-744 (CO₂)": "gwp_r744"}


def czynnik_chlodniczy(zlecenie):
    """Czynnik chłodniczy agregatu (puste = pomiń). ValueError dla nieznanego."""
    if str(zlecenie.get("czynnik_chlodniczy")).strip() == "Pomiń (tylko +12% CO\u2082)":   # dawna nazwa w plikach CSV
        return CZYNNIK_POMIN
    return _wybor(zlecenie, "czynnik_chlodniczy", CZYNNIKI, CZYNNIK_POMIN, "czynnik chłodniczy")


UWAGA_KOBIZE = "Wskaźnik KOBiZE obejmuje tylko CO₂ ze spalania, więc emisje z prądu to dolne oszacowanie CO₂e."


def uwaga_o_wskazniku(zlecenia, trakcja):
    """UWAGA_KOBIZE, gdy wynik któregokolwiek zlecenia korzysta z tego wskaźnika (kolej lub ciężarówka elektryczna), inaczej None."""
    if trakcja == "elektryczna (Polska)":
        return UWAGA_KOBIZE
    for z in zlecenia:
        z = {k: v for k, v in z.items() if not (v is None or (isinstance(v, float) and math.isnan(v)))}
        if paliwo_drogowe(z) == "Elektryczny" and PRADY[prad_ladowania(z)] == "wsp_siec_pl":
            return UWAGA_KOBIZE
    return None


def statek(zlecenie):
    """Typ statku żeglugi śródlądowej (puste = domyślny). ValueError dla nieznanego."""
    return _wybor(zlecenie, "statek", STATKI, STATEK_DOMYSLNY, "typ statku")


def rodzaj_lotu(zlecenie):
    """Rodzaj przewozu lotniczego (puste = nieznany). ValueError dla nieznanego."""
    return _wybor(zlecenie, "rodzaj_lotu", LOTY, LOT_DOMYSLNY, "rodzaj przewozu lotniczego")


def klucz_kolej(ladunek, trakcja):
    """Klucz parametru współczynnika kolejowego dla rodzaju ładunku i trakcji (trakcja musi być znana)."""
    if ladunek == LADUNEK_SREDNI:
        return TRAKCJE[trakcja]
    if ladunek == LADUNEK_KONTENER:
        return TRAKCJE_KONTENER[trakcja]
    return f"co2_rail_{_SLUG_LADUNKU[ladunek]}_{_SUFIKS_TRAKCJI[trakcja]}"


KOLUMNY_CSV = ["id", "skad", "dokad", "km_drogowe", "masa_t", "objetosc_m3", "termin_dni"]
MAKS_BAJTOW = 5_000_000
MAKS_WIERSZY = 5000
LIMITY = {"km_drogowe": 20000.0, "km_kolejowe": 20000.0, "km_lotnicze": 20000.0, "km_wodne": 20000.0, "km_morskie": 20000.0, "dowoz_nadawca_km": 20000.0, "dowoz_odbiorca_km": 20000.0, "masa_t": 10000.0, "objetosc_m3": 100000.0, "termin_dni": 365.0}  # jak w formularzu
MAKS_BLEDOW = 10


def _parametry_ladunkow():
    """Wiersze parametrów (jak w parametry.csv) dla dodatkowych rodzajów ładunku kolejowego z data/kolej_ladunki.csv."""
    zrodlo = ("GLEC Framework v3.1 (Smart Freight Centre, 2024), Module 2, Table {t} (s. {s}): European rail {k} traction {en}, {opis}; "
              "oryginał: knowledgeplatform.ecta.com/wp-content/uploads/2024/10/GLEC_FRAMEWORK_v3_23_10_24_B.pdf")
    weryfikacja = "ZWERYFIKOWANO w oryginale GLEC v3.1 (2026-12-08)"
    wiersze = []
    for r in LADUNKI_DODATKOWE.itertuples():
        zal = f"Europa; obciążenie {r.zaladowanie_proc}% i puste przebiegi {r.puste_proc}%; WTW; wartość dla ładunku: {r.nazwa_en}"
        wiersze += [
            dict(klucz=f"co2_rail_{r.slug}_diesel", wartosc=round(r.diesel_wtw_g / 1000, 5), jednostka="kgCO2e/tkm",
                 opis=f"Kolej - trakcja spalinowa - {r.nazwa} (UE)", rok=2024, zalozenia=zal, status=weryfikacja,
                 zrodlo=zrodlo.format(t=4, s=96, k="diesel", en=r.nazwa_en, opis=f"WTW {r.diesel_wtw_g} g CO2e/t-km")),
            dict(klucz=f"co2_rail_{r.slug}_electric", wartosc=round(r.el_total_g / 1000, 5), jednostka="kgCO2e/tkm",
                 opis=f"Kolej - trakcja elektryczna - {r.nazwa} (UE)", rok=2024,
                 zalozenia=zal + "; średni miks energii elektrycznej UE 2024", status=weryfikacja,
                 zrodlo=zrodlo.format(t=5, s=97, k="electric", en=r.nazwa_en,
                                      opis=f"total {r.el_total_g} g CO2e/t-km (straty sieciowe {r.el_straty_g} + wytwarzanie {r.el_wytwarzanie_g})")),
            dict(klucz=f"co2_rail_{r.slug}_electric_pl", wartosc=round((r.el_wytwarzanie_g * KOBIZE_PL_KG_MWH / GLEC_UE_G_KWH + r.el_straty_g) / 1000, 4),
                 jednostka="kgCO2e/tkm", opis=f"Kolej - trakcja elektryczna - {r.nazwa} - miks energii elektrycznej Polski (szacunek)", rok=2024,
                 zalozenia=zal + "; wytwarzanie skalowane proporcją wskaźnika KOBiZE do średniej UE, wynik jest dolnym oszacowaniem (bez emisji upstream)",
                 status="SZACUNEK - wskaźnik KOBiZE zweryfikowany w oryginale (2026-12-08); DO WERYFIKACJI: brak emisji upstream (paliwa CH4 N2O) - wynik jest dolnym oszacowaniem",
                 zrodlo=(f"Obliczenie własne: {r.el_wytwarzanie_g} x ({KOBIZE_PL_KG_MWH:.0f} / {GLEC_UE_G_KWH}) + {r.el_straty_g} g CO2e/t-km. "
                         f"{r.el_wytwarzanie_g} i {r.el_straty_g} z GLEC v3.1 Table 5 ({r.nazwa_en}); 356.4 g/kWh to średnia UE z GLEC v3.1 Module 1; "
                         "553 kg/MWh to wskaźnik KOBiZE dla odbiorców końcowych (CO2 - dane za 2024), Tabela 2 na s. 5 publikacji za 2024 rok")),
            dict(klucz=f"co2_rail_{r.slug}_electric_pl_co2e", wartosc=round((r.el_wytwarzanie_g * PL_CO2E_KG_MWH / GLEC_UE_G_KWH + r.el_straty_g) / 1000, 4),
                 jednostka="kgCO2e/tkm", opis=f"Kolej - trakcja elektryczna - {r.nazwa} - miks energii elektrycznej Polski (CO2e wg rozporządzenia, szacunek)", rok=2025,
                 zalozenia=zal + "; wytwarzanie skalowane proporcją urzędowego wskaźnika CO2eq (171,3 g/MJ, rozp. Dz.U. 2024 poz. 1439) do średniej UE; zakres wskaźnika nieokreślony",
                 status="SZACUNEK - wskaźnik z rozporządzenia (Dz.U. 2024 poz. 1439) przeczytany w tekście aktu (2026-12-21); DO WERYFIKACJI: zakres wskaźnika (upstream, straty przesyłu)",
                 zrodlo=(f"Obliczenie własne: {r.el_wytwarzanie_g} x ({PL_CO2E_KG_MWH:.2f} / {GLEC_UE_G_KWH}) + {r.el_straty_g} g CO2e/t-km. "
                         f"{r.el_wytwarzanie_g} i {r.el_straty_g} z GLEC v3.1 Table 5 ({r.nazwa_en}); 616.68 kg/MWh = 171,3 gCO2eq/MJ x 3,6 z rozporządzenia MKiŚ z 24.09.2024 (Dz.U. 2024 poz. 1439)")),
        ]
    df = pd.DataFrame(wiersze)
    for kolumna in ("zrodlo", "zalozenia"):   # liczby w opisach po polsku; numery wersji (v3.1) zostają
        df[kolumna] = df[kolumna].str.replace(r"(?<![\w.])(\d+)\.(\d+)(?![\w.])", r"\1,\2", regex=True)
    return df


def _parametry_etoll():
    """Wiersze parametrów (jak w parametry.csv) ze stawkami e-TOLL z data/etoll_<rok>.csv."""
    nazwa = {"do12": "pojazdy powyżej 3,5 t i poniżej 12 t DMC", "od12": "pojazdy od 12 t DMC"}
    euro = {"e2": "max EURO 2", "e3": "EURO 3", "e4": "EURO 4", "e5": "min EURO 5 (w tym EURO VI)"}
    droga = {"as": "autostrady i drogi ekspresowe (A i S)", "gpg": "drogi krajowe GP i G"}
    wiersze = []
    for r in ETOLL.itertuples():
        akt, url = ETOLL_ZRODLA[r.rok]
        for k, kol in (("as", r.as_zl_km), ("gpg", r.gpg_zl_km)):
            wiersze.append(dict(
                klucz=f"etoll_{r.rok}_{r.masa}_{r.euro}_{k}", wartosc=float(kol), jednostka="PLN/km",
                opis=f"Opłata e-TOLL {r.rok} za 1 km - {nazwa[r.masa]} - {euro[r.euro]} - {droga[k]}",
                zrodlo=f"{akt}; oryginał: {url}", rok=int(r.rok),
                zalozenia="Stawka za przejazd 1 km drogi krajowej; DMC łącznie z przyczepą (naczepą); model przybliża klasy mas pojazdów z GLEC do przedziałów do 12 t i od 12 t",
                status=f"ZWERYFIKOWANO w oryginale Monitora Polskiego (2026-12-21); kolumny przypisane jawnie w załącznikach"))
    return pd.DataFrame(wiersze)


# Parametry kosztu i czasu, które użytkownik może zastąpić własnymi stawkami z ofert przewoźników: klucz -> (nazwa, jednostka, wartość minimalna).
NADPISYWALNE = {"koszt_road": ("Koszt przewozu drogowego (bez opłat drogowych)", "PLN/tkm", 0.0),
                "koszt_pusty_km": ("Koszt kilometra pustego powrotu", "PLN/km", 0.0),
                "predkosc_jazdy_road": ("Średnia prędkość jazdy ciężarówki", "km/h", 1.0),
                "koszt_rail": ("Koszt przewozu kolejowego", "PLN/tkm", 0.0),
                "predkosc_rail": ("Średnia prędkość handlowa kolei", "km/h", 1.0),
                "oczekiwanie_pociag_h": ("Oczekiwanie na odjazd pociągu", "h", 0.0),
                "koszt_transship": ("Koszt jednego przeładunku", "PLN/t", 0.0),
                "koszt_bocznica": ("Koszt obsługi jednej bocznicy", "PLN/t", 0.0),
                "czas_transship": ("Czas jednego przeładunku z oczekiwaniem", "h", 0.0),
                "dowoz_km": ("Domyślny dowóz do terminala", "km", 0.0)}


def z_nadpisaniami(P, df, nadpisania):
    """Kopia parametrów z wartościami wpisanymi przez użytkownika (słownik klucz -> liczba; tylko klucze z NADPISYWALNE) oraz
    tabela źródeł z zaznaczonymi zmianami (status „UŻYTKOWNIK”). Wartość równa domyślnej nie jest zmianą. ValueError dla nieznanego
    klucza, wartości nieskończonej/NaN albo poniżej minimum."""
    P2, df2 = dict(P), df.copy()
    for klucz, v in (nadpisania or {}).items():
        if klucz not in NADPISYWALNE:
            raise ValueError(f"Nie można zmienić parametru {klucz!r} (dozwolone: {', '.join(NADPISYWALNE)})")
        try:
            x = float(v)
        except (TypeError, ValueError):
            raise ValueError(f"Parametr {klucz}: {v!r} nie jest liczbą") from None
        nazwa, _, minimum = NADPISYWALNE[klucz]
        if not math.isfinite(x) or x < minimum:
            raise ValueError(f"Parametr {klucz} ({nazwa}): wartość {x:g} jest nieprawidłowa (minimum {minimum:g})")
        if x == P[klucz]:
            continue
        P2[klucz] = x
        i = df2.index[df2["klucz"] == klucz][0]
        df2.loc[i, "wartosc"] = x
        df2.loc[i, "status"] = f"UŻYTKOWNIK - wartość wpisana przez użytkownika (domyślna {P[klucz]:g}); źródło: oferta przewoźnika lub własna kalkulacja"
        df2.loc[i, "zrodlo"] = "wartość wpisana przez użytkownika"
    return P2, df2


def wczytaj_parametry(sciezka=DANE):
    """Zwraca (słownik klucz->wartość liczbowa, DataFrame ze źródłami do raportu).
    Dla domyślnego pliku doliczane są parametry dodatkowych rodzajów ładunku kolejowego (data/kolej_ladunki.csv)."""
    df = pd.read_csv(sciezka, dtype={"wartosc": float})
    if Path(sciezka) == DANE:
        df = pd.concat([df, _parametry_ladunkow()[list(df.columns)], _parametry_etoll()[list(df.columns)]], ignore_index=True)
    return dict(zip(df["klucz"], df["wartosc"])), df


def _liczba(x, domyslna=0.0):
    """Puste pole, None i NaN (np. brakująca komórka w CSV) traktuje jako wartość domyślną."""
    return domyslna if x is None or x == "" or pd.isna(x) else float(x)


def czy_tak(x):
    """Interpretuje pole tak/nie z CSV lub formularza. Puste, NaN i nieznane wartości oznaczają „nie”."""
    if x is None or (not isinstance(x, str) and pd.isna(x)):
        return False
    if isinstance(x, str):
        return x.strip().lower() in ("tak", "t", "1", "true", "yes", "y", "prawda")
    return bool(x)


def bocznice(zlecenie):
    """(nadawca ma bocznicę, odbiorca ma bocznicę). Stare pole `bocznica` dotyczy obu stron, a pola
    `bocznica_nadawca` i `bocznica_odbiorca` (jeśli wypełnione) je nadpisują."""
    ogolna = czy_tak(zlecenie.get("bocznica"))
    def strona(klucz):
        v = zlecenie.get(klucz)
        return ogolna if v is None or v == "" or (not isinstance(v, str) and pd.isna(v)) else czy_tak(v)
    return strona("bocznica_nadawca"), strona("bocznica_odbiorca")


def oblicz_warianty(zlecenie, P, trakcja=TRAKCJA_DOMYSLNA):
    """Zwraca słownik wariant -> {co2_kg, koszt_pln, czas_dni, na_czas}.
    zlecenie: km_drogowe, masa_t, objetosc_m3, termin_dni, opcjonalnie km_kolejowe."""
    km = float(zlecenie["km_drogowe"])
    km_rail = _liczba(zlecenie.get("km_kolejowe")) or km  # brak km kolejowych: kolej liczona po trasie drogowej
    masa = float(zlecenie["masa_t"])
    if km <= 0 or masa <= 0:
        raise ValueError("Odległość i masa muszą być dodatnie")
    rozl = max(masa, _liczba(zlecenie.get("objetosc_m3")) * P["gestosc_ref"])  # masa rozliczeniowa
    if trakcja not in TRAKCJE:
        raise ValueError(f"Nieznana trakcja kolejowa: {trakcja!r} (dozwolone: {', '.join(TRAKCJE)})")
    # Kontrolowana temperatura (chłodnia): GLEC zaleca +12% do współczynników drogi i kolei (przeładunek bez zmian).
    uplift = P["mnoznik_chlodnia"] if czy_tak(zlecenie.get("chlodnia")) else 1.0
    co2_rail_kont = P[TRAKCJE_KONTENER[trakcja]] * uplift
    co2_rail = P[klucz_kolej(ladunek_kolej(zlecenie), trakcja)] * uplift
    co2_road = wspolczynnik_drogi(zlecenie, P) * uplift
    d1, d2 = dowozy(zlecenie, P)
    dsum = d1 + d2   # dowóz do terminala/lotniska/portu po obu stronach
    koszt_road = P["koszt_road"] * P.get(MNOZNIK_KOSZTU.get(klasa_efektywna(zlecenie)), 1.0)
    # e-TOLL i ewentualny pusty powrót: od pojazdu i kilometra jazdy po drogach płatnych (na każdym odcinku drogowym), osobno od stawki przewoźnika
    pojazdy = liczba_pojazdow(zlecenie, rozl)
    dodatki_km = oplata_za_km(zlecenie, P) * pojazdy
    if powrot_pojazdu(zlecenie) == POWROT_PUSTY:   # każdy kilometr jazdy z ładunkiem to też kilometr pustego powrotu
        dodatki_km += (P["koszt_pusty_km"] + oplata_za_km(zlecenie, P)) * pojazdy
    nadawca, odbiorca = bocznice(zlecenie)
    d = d2 if nadawca and not odbiorca else d1   # kolej z jedną bocznicą: dowóz tylko po stronie bez bocznicy
    wynik = {
        "Drogowy": dict(
            co2_kg=masa * km * co2_road,
            koszt_pln=rozl * km * koszt_road + km * dodatki_km,
            czas_h=czas_drogowy_h(km, liczba_kierowcow(zlecenie), P),
        ),
        # kolej "od bocznicy do bocznicy": bez dowozu i bez przeładunku, więc dostępna tylko, gdy nadawca i odbiorca
        # mają bocznicę. W przeciwnym razie trzeba dowozu i przeładunku, czyli wariantu intermodalnego.
        "Kolejowy": dict(
            co2_kg=masa * km_rail * co2_rail,
            koszt_pln=rozl * km_rail * P["koszt_rail"] + 2 * rozl * P["koszt_bocznica"],
            czas_h=km_rail / P["predkosc_rail"] + P["oczekiwanie_pociag_h"],
        ),
        # kolej z jedną bocznicą: dowóz i przeładunek tylko po stronie bez bocznicy
        "Kolej z dowozem": dict(
            co2_kg=masa * (d * co2_road + km_rail * co2_rail) + masa * P["co2_transship"],
            koszt_pln=rozl * (d * koszt_road + km_rail * P["koszt_rail"]) + rozl * (P["koszt_transship"] + P["koszt_bocznica"]) + d * dodatki_km,
            czas_h=d / P["predkosc_road"] + km_rail / P["predkosc_rail"] + P["czas_transship"] + P["oczekiwanie_pociag_h"],
        ),
        "Intermodalny": dict(
            co2_kg=masa * (dsum * co2_road + km_rail * co2_rail_kont) + 2 * masa * P["co2_transship"],
            koszt_pln=rozl * (dsum * koszt_road + km_rail * P["koszt_rail"]) + 2 * rozl * P["koszt_transship"] + dsum * dodatki_km,
            czas_h=dsum / P["predkosc_road"] + km_rail / P["predkosc_rail"] + 2 * P["czas_transship"] + P["oczekiwanie_pociag_h"],
        ),
    }
    # Lotniczy i wodny śródlądowy: dowóz po obu stronach, przeładunek na lotnisku/w porcie, brak uplift chłodni (GLEC dotyczy drogi i kolei).
    km_lot = _liczba(zlecenie.get("km_lotnicze")) or km * P["wsp_lot"]
    km_lot_ef = km_lot + P["dodatek_lot_km"]
    pref = LOTY[rodzaj_lotu(zlecenie)]
    co2_air = P[pref + ("_krotki" if km_lot < P["prog_lot_km"] else "_daleki")]
    co2_water = P[STATKI[statek(zlecenie)]]
    km_woda = _liczba(zlecenie.get("km_wodne")) or km * P["wsp_woda"]
    wynik["Lotniczy"] = dict(
        co2_kg=masa * (dsum * co2_road + km_lot_ef * co2_air) + 2 * masa * P["co2_transship"],
        koszt_pln=rozl * (dsum * koszt_road + km_lot_ef * P["koszt_air"]) + 2 * rozl * P["koszt_transship"] + dsum * dodatki_km,
        czas_h=dsum / P["predkosc_road"] + km_lot_ef / P["predkosc_air"] + 2 * P["czas_air_obsluga"],
    )
    klucz_morze = STATKI_MORSKIE[statek_morski(zlecenie)]
    co2_sea = P["co2_sea_teu"] / P["t_na_teu"] if klucz_morze is None else P[klucz_morze]   # kontenerowiec: g/TEU-km -> g/t-km
    km_morze = _liczba(zlecenie.get("km_morskie")) or km * P["wsp_morze"]
    wynik["Morski"] = dict(
        co2_kg=masa * (dsum * co2_road + km_morze * co2_sea) + 2 * masa * P["co2_transship"],
        koszt_pln=rozl * (dsum * koszt_road + km_morze * P["koszt_sea"]) + 2 * rozl * P["koszt_transship"] + dsum * dodatki_km,
        czas_h=dsum / P["predkosc_road"] + km_morze / P["predkosc_sea"] + 2 * P["czas_port_morski"],
    )
    wynik["Wodny śródlądowy"] = dict(
        co2_kg=masa * (dsum * co2_road + km_woda * co2_water) + 2 * masa * P["co2_transship"],
        koszt_pln=rozl * (dsum * koszt_road + km_woda * P["koszt_water"]) + 2 * rozl * P["koszt_transship"] + dsum * dodatki_km,
        czas_h=dsum / P["predkosc_road"] + km_woda / P["predkosc_water"] + 2 * P["czas_transship"],
    )
    wynik = {n: wynik[n] for n in WARIANTY}   # stała kolejność wariantów
    # Wyciek czynnika chłodniczego z agregatu naczepy (GLEC Module 3): roczny wyciek rozłożony na godziny jazdy drogowej.
    # Tylko część drogowa; agregaty kontenerów kolejowych, lotniczych i morskich nie są modelowane.
    klucz_gwp = CZYNNIKI[czynnik_chlodniczy(zlecenie)]
    if klucz_gwp and uplift > 1:
        kg_rok = P["ch_naczepa_kg"] * P["ch_wyciek_rok"] * P[klucz_gwp]
        km_drogi = {"Drogowy": km, "Kolej z dowozem": d, "Intermodalny": dsum, "Lotniczy": dsum, "Wodny śródlądowy": dsum, "Morski": dsum}
        for n, km_d in km_drogi.items():
            wynik[n]["co2_kg"] += kg_rok * (km_d / P["predkosc_road"]) / P["godz_chlodni_rok"]
    termin = zlecenie.get("termin_dni")
    for nazwa, w in wynik.items():
        w["dostepny"] = {"Kolejowy": nadawca and odbiorca, "Kolej z dowozem": nadawca != odbiorca,
                         "Lotniczy": czy_tak(zlecenie.get("lotnisko")),
                         "Wodny śródlądowy": czy_tak(zlecenie.get("droga_wodna")),
                         "Morski": czy_tak(zlecenie.get("port_morski"))}.get(nazwa, True)
        w["czas_dni"] = w.pop("czas_h") / 24
        w["na_czas"] = True if termin in (None, "") or pd.isna(termin) else w["czas_dni"] <= float(termin)
    return wynik


WARIANTY_KOLEJOWE = ["Kolejowy", "Kolej z dowozem", "Intermodalny"]
MAKS_KM_PROGU = 20000.0


def progi_oplacalnosci(zlecenie, P, trakcja=TRAKCJA_DOMYSLNA, czas=True):
    """Odległość drogowa [km], od której wariant kolejowy jest tańszy, ma mniejsze CO2 albo jest szybszy niż drogowy:
    {wariant: {"koszt": km, "co2": km, "czas": km}}. Wartość 0.0 = zawsze (od 1 km), None = nigdy do MAKS_KM_PROGU.
    Liczone z modelu dla parametrów tego zlecenia (masa, klasa, ładunek, dowozy, stawki), przy zachowaniu proporcji km kolejowych do drogowych.
    Koszt i CO2 są liniowe względem km, więc próg to miejsce zerowe prostej wyznaczonej z dwóch punktów; czas ma skoki (przerwy kierowcy),
    więc jest szukany skanem co 10 km (czas=False pomija skan: dla pojedynczego zlecenia jest tani, ale nie dla tysięcy wierszy CSV)."""
    km0 = float(zlecenie["km_drogowe"])
    r = (_liczba(zlecenie.get("km_kolejowe")) or km0) / km0
    def wyn(k):
        return oblicz_warianty(dict(zlecenie, km_drogowe=k, km_kolejowe=k * r), P, trakcja)
    w1, w2 = wyn(1000.0), wyn(2000.0)
    progi = {}
    for nazwa in WARIANTY_KOLEJOWE:
        p = {}
        for klucz, pole in (("koszt", "koszt_pln"), ("co2", "co2_kg")):
            f1, f2 = w1[nazwa][pole] - w1["Drogowy"][pole], w2[nazwa][pole] - w2["Drogowy"][pole]
            b = (f2 - f1) / 1000.0
            a = f1 - b * 1000.0
            if b >= 0:   # nie zyskuje z odległością: lepszy tylko, gdy już w punkcie zerowym (stała przewaga)
                p[klucz] = 0.0 if a <= 0 and b == 0 else None
            else:
                miejsce = -a / b
                p[klucz] = 0.0 if miejsce <= 1 else (None if miejsce > MAKS_KM_PROGU else miejsce)
        p["czas"] = None
        progi[nazwa] = p
    if czas:
        szukane = set(WARIANTY_KOLEJOWE)
        for k in range(1, int(MAKS_KM_PROGU) + 1, 10):
            w = wyn(float(k))
            for nazwa in sorted(szukane):
                if w[nazwa]["czas_dni"] <= w["Drogowy"]["czas_dni"]:
                    progi[nazwa]["czas"] = float(k)
                    szukane.discard(nazwa)
            if not szukane:
                break
    return progi


def ostrzezenia(zlecenie, P, trakcja=TRAKCJA_DOMYSLNA):
    """Ostrzeżenia o wariantach, które na tak krótkiej trasie nie mają sensu (lista napisów, pusta = brak uwag).
    Próg opłacalności kolei jest liczony z modelu (`progi_oplacalnosci`), a nie stałą wartością."""
    km = float(zlecenie["km_drogowe"])
    dsum = sum(dowozy(zlecenie, P))
    if km <= dsum:
        return [f"Trasa ({km:.0f} km) nie jest dłuższa niż dwa dowozy do terminali (łącznie {dsum:.0f} km): "
                "wariant Intermodalny nie ma sensu, a „Kolej z dowozem” jest wątpliwy."]
    nadawca, odbiorca = bocznice(zlecenie)
    dostepne = ["Intermodalny"] + (["Kolej z dowozem"] if nadawca != odbiorca else []) + (["Kolejowy"] if nadawca and odbiorca else [])
    progi = progi_oplacalnosci(zlecenie, P, trakcja, czas=False)
    kosztowe = {n: progi[n]["koszt"] for n in dostepne if progi[n]["koszt"] is not None}
    if not kosztowe:
        return [f"Przy obecnych parametrach żaden dostępny wariant kolejowy nie jest tańszy niż drogowy na trasach do {MAKS_KM_PROGU:.0f} km "
                "(sprawdź stawki kolei, przeładunku i dowozu)."]
    najlepszy_wariant = min(kosztowe, key=kosztowe.get)
    prog = kosztowe[najlepszy_wariant]
    if km >= prog:
        return []
    co2 = progi[najlepszy_wariant]["co2"]
    emisje = f"niższe emisje CO₂e od ok. {co2:.0f} km" if co2 is not None else "emisje CO₂e nie są niższe na tych trasach"
    return [f"Trasa ({km:.0f} km) jest krótsza niż próg opłacalności kolei: najtańszy dostępny wariant kolejowy („{najlepszy_wariant}”) "
            f"jest droższy niż drogowy poniżej ok. {prog:.0f} km ({emisje}). Próg wynika z parametrów modelu (stawki PRZYKŁAD)."]


def ranking(warianty, wagi):
    """Ocena 0-1 (niżej = lepiej): znormalizowane min-max w skali logarytmicznej CO2/koszt/czas ważone. Warianty po terminie lub niedostępne (kolej bez wymaganych bocznic) dostają None."""
    suma = sum(wagi.values())
    if suma <= 0:
        raise ValueError("Suma wag musi być dodatnia")
    ok = {n: w for n, w in warianty.items() if w["na_czas"] and w.get("dostepny", True)}
    klucze = {"co2": "co2_kg", "koszt": "koszt_pln", "czas": "czas_dni"}
    wyniki = {n: None for n in warianty}
    for n, w in ok.items():
        s = 0.0
        for k, pole in klucze.items():
            wart = [x[pole] for x in ok.values()]
            lo, hi = min(wart), max(wart)
            if hi == lo:
                continue
            if lo > 0:   # skala logarytmiczna: skrajny wariant (np. lot) nie ściska różnic między pozostałymi
                s += wagi[k] * (math.log(w[pole] / lo) / math.log(hi / lo))
            else:
                s += wagi[k] * (w[pole] - lo) / (hi - lo)
        wyniki[n] = s / suma
    return wyniki


def najlepszy(warianty, wagi):
    r = {n: s for n, s in ranking(warianty, wagi).items() if s is not None}
    return min(r, key=r.get) if r else None


# Przypadek pokazowy dla przycisku „Pokaż przykład” (klucze to klucze widgetów formularza). Odległości są stałe, żeby pokaz działał bez sieci:
# Gdańsk – Wrocław: 484 km drogą, 476 km koleją, 376 km po linii prostej (lot), z routingu 2026-12-27.
PRZYKLAD_POKAZOWY = dict(skad="Gdańsk", dokad="Wrocław", klient="Przykład pokazowy", km=484.0, km_rail=476.0, km_lot=376.0,
                         masa=24.0, obj=60.0, termin=5.0, klasa=KLASA_AUTO, ladunek=LADUNKI_KOLEJ[0], b_nadawca=True, b_odbiorca=True,
                         lotnisko=False, droga_wodna=False, port_morski=False, chlodnia=False, km_wod=0.0, km_mor=0.0, typ_statku=STATEK_DOMYSLNY)


def podsumowanie_dla_komisji(sciezka, df_parametry):
    """Wczytuje dokumentacja/dla_komisji.md i podstawia liczby policzone z modelu i parametrów (nie wpisane ręcznie, więc się nie zestarzeją)."""
    st = df_parametry["status"].astype(str)
    liczby = {"WARIANTY": len(WARIANTY), "PARAMETRY": len(df_parametry), "ZWERYFIKOWANE": int(st.str.startswith("ZWERYFIKOWANO").sum()),
              "PRZYKLADOWE": int(st.str.startswith("PRZYKŁAD").sum()), "KLASY": len(KLASY_POJAZDU), "LADUNKI": len(LADUNKI_KOLEJ)}
    tekst = Path(sciezka).read_text(encoding="utf-8")
    for k, v in liczby.items():
        tekst = tekst.replace("{{" + k + "}}", str(v))
    return tekst


def odpowiedniki(co2_kg, sciezka=None):
    """Przelicza emisję (kg CO2e) na codzienne odpowiedniki z data/odpowiedniki.csv: lista słowników
    {klucz, nazwa, ilosc, jednostka, zrodlo, status}. Dla braku lub niepoprawnej emisji (None, NaN, <0) zwraca []."""
    try:
        e = float(co2_kg)
    except (TypeError, ValueError):
        return []
    if not math.isfinite(e) or e < 0:
        return []
    df = pd.read_csv(sciezka or Path(__file__).parent / "data" / "odpowiedniki.csv", encoding="utf-8")
    return [dict(klucz=r.klucz, nazwa=r.nazwa, ilosc=e / r.kg_co2_na_jednostke, jednostka=r.jednostka,
                 zrodlo=r.zrodlo, status=r.status) for r in df.itertuples()]


def liczba_pl(x, miejsca=0, znak=False):
    """Liczba dla człowieka: przecinek dziesiętny i niełamliwa spacja między tysiącami (znak=True dopisuje też „+”)."""
    return f"{x:{'+' if znak else ''},.{miejsca}f}".replace(",", "\u00a0").replace(".", ",")


class _Slad(dict):
    """Słownik parametrów, który zapamiętuje, po które klucze sięgnął model."""

    def __init__(self, P):
        super().__init__(P)
        self.uzyte = set()

    def __getitem__(self, klucz):
        self.uzyte.add(klucz)
        return super().__getitem__(klucz)

    def get(self, klucz, domyslna=None):
        return self[klucz] if klucz in self else domyslna


def uzyte_parametry(zlecenia, P, trakcja=TRAKCJA_DOMYSLNA):
    """Klucze parametrów, z których policzono warianty podanych zleceń (słowniki jak dla oblicz_warianty; None i NaN = brak pola)."""
    slad = _Slad(P)
    for z in zlecenia:
        oblicz_warianty({k: v for k, v in z.items() if not (v is None or (isinstance(v, float) and math.isnan(v)))}, slad, trakcja)
    return slad.uzyte


def format_ilosci(x):
    """Czytelny zapis liczby odpowiedników: >=100 bez miejsc po przecinku, >=10 jedno, mniej dwa; separator polski."""
    t = f"{x:,.0f}" if x >= 100 else f"{x:.1f}" if x >= 10 else f"{x:.2f}"
    return t.replace(",", " ").replace(".", ",")


def wczytaj_csv(dane: bytes) -> pd.DataFrame:
    """Wczytuje CSV z bajtów: UTF-8 (z BOM lub bez), UTF-16 (z BOM) albo cp1250 (domyślny „CSV” polskiego Excela), separator , ; lub tabulator.
    Wszystkie wartości zostają tekstem (zera wiodące w id, przecinek dziesiętny), a nazwy kolumn są normalizowane."""
    if len(dane) > MAKS_BAJTOW:
        raise ValueError(f"Plik jest za duży (maksymalnie {MAKS_BAJTOW // 1_000_000} MB)")
    # BOM UTF-16 (Excel „Tekst Unicode”): plik ma bajty zerowe, więc rozpoznajemy go przed kontrolą danych binarnych
    utf16 = dane[:2] in (b"\xff\xfe", b"\xfe\xff")
    if not utf16 and b"\x00" in dane[:8192]:
        raise ValueError("To nie wygląda na plik CSV (zawiera dane binarne). Zapisz listę zleceń jako CSV.")
    try:
        tekst = dane.decode("utf-16") if utf16 else dane.decode("utf-8-sig")
    except UnicodeDecodeError:
        tekst = dane.decode("cp1250", errors="replace")
    if not tekst.strip():
        raise ValueError("Plik jest pusty")
    pierwsza = next(l for l in tekst.splitlines() if l.strip())
    sep = max([",", ";", "\t"], key=lambda c: (pierwsza.count(c), c == ","))
    try:
        df = pd.read_csv(io.StringIO(tekst), sep=sep, dtype=str, keep_default_na=False, skipinitialspace=True)
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as e:
        raise ValueError(f"Nie udało się odczytać pliku CSV: {e}") from e
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    df = df[~df.apply(lambda r: all(str(x).strip() == "" for x in r), axis=1)]  # wiersze złożone z samych separatorów
    if df.empty:
        raise ValueError("Plik nie zawiera żadnych zleceń (jest tylko nagłówek)")
    if len(df) > MAKS_WIERSZY:
        raise ValueError(f"Za dużo wierszy: {len(df)} (maksymalnie {MAKS_WIERSZY})")
    return df


def _parsuj_liczbe(x):
    """Liczba z tekstu (akceptuje przecinek dziesiętny i spacje); None dla pustego pola; ValueError dla reszty."""
    if x is None or (not isinstance(x, str) and pd.isna(x)):
        return None
    if isinstance(x, str):
        t = x.strip().replace("\u00a0", "").replace(" ", "")
        if t == "":
            return None
        v = float(t.replace(",", "."))
    else:
        v = float(x)
    if not math.isfinite(v):
        raise ValueError("nie jest liczbą skończoną")
    return v


def _sprawdz_wiersz(z, kolumna, wymagana, dodatnia):
    """Zwraca (wartość|None, komunikat błędu|None) dla jednej liczbowej kolumny zlecenia."""
    surowa = z.get(kolumna)
    try:
        v = _parsuj_liczbe(surowa)
    except ValueError:
        return None, f"kolumna {kolumna}: „{surowa}” nie jest liczbą"
    if v is None:
        return None, (f"kolumna {kolumna}: brak wartości" if wymagana else None)
    if v < 0 or (dodatnia and v == 0):
        return None, f"kolumna {kolumna}: {'musi być większa od zera' if dodatnia else 'nie może być ujemna'} (jest {v:g})"
    if v > LIMITY[kolumna]:
        return None, f"kolumna {kolumna}: {v:g} przekracza dopuszczalne maksimum ({LIMITY[kolumna]:g})"
    return v, None


def bezpieczny_csv(df) -> bytes:
    """CSV do pobrania w UTF-8 z BOM (Excel). Teksty zaczynające się od = + - @ tabulatora lub CR dostają apostrof,
    żeby Excel nie wykonał ich jako formuł (wstrzyknięcie formuł z danych użytkownika)."""
    def neutralizuj(v):
        return "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r") else v
    out = df.copy()
    for kolumna in out.columns:
        if out[kolumna].dtype == object:
            out[kolumna] = out[kolumna].map(neutralizuj)
    return out.to_csv(index=False).encode("utf-8-sig")


def przetworz_csv(df, P, wagi, trakcja=TRAKCJA_DOMYSLNA):
    """Lista zleceń z CSV -> tabela z wariantem rekomendowanym i wartościami dla każdego wariantu.
    Waliduje wszystkie wiersze i zgłasza jednym ValueError wszystkie problemy (do MAKS_BLEDOW) po polsku."""
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    brak = [k for k in KOLUMNY_CSV if k not in df.columns]
    if brak:
        raise ValueError(f"Brak kolumn w CSV: {', '.join(brak)}")
    bledy, zlecenia = [], []
    widziane = {}
    for i, (_, wiersz) in enumerate(df.iterrows()):
        nr = i + 2
        z = {k: ("" if (not isinstance(v, str) and pd.isna(v)) else v) for k, v in wiersz.to_dict().items()}
        z["id"] = str(z["id"]).strip()
        problemy = []
        if z["id"]:
            if z["id"] in widziane:
                problemy.append(f"kolumna id: „{z['id']}” powtarza się (wiersz {widziane[z['id']]})")
            else:
                widziane[z["id"]] = nr
        for kol, wym, dod in (("km_drogowe", True, True), ("masa_t", True, True), ("objetosc_m3", False, True),
                              ("termin_dni", False, False), ("km_kolejowe", False, True),
                              ("km_lotnicze", False, True), ("km_wodne", False, True), ("km_morskie", False, True),
                              ("dowoz_nadawca_km", False, False), ("dowoz_odbiorca_km", False, False)):
            if kol not in z:
                continue
            v, blad = _sprawdz_wiersz(z, kol, wym, dod)
            if blad:
                problemy.append(blad)
            z[kol] = v
        if kol_ok := not problemy:
            z["objetosc_m3"] = z.get("objetosc_m3") or 0.0
            z["termin_dni"] = z.get("termin_dni") or None  # puste lub 0 = brak terminu
        bledy.extend(f"Wiersz {nr}: {p}" for p in problemy)
        zlecenia.append(z if kol_ok else None)
    if bledy:
        pokaz = bledy[:MAKS_BLEDOW]
        reszta = f"\n… oraz {len(bledy) - MAKS_BLEDOW} więcej błędów" if len(bledy) > MAKS_BLEDOW else ""
        raise ValueError("\n".join(pokaz) + reszta)
    wiersze = []
    for nr, z in enumerate(zlecenia, start=2):
        try:
            w = oblicz_warianty(z, P, trakcja)
        except (ValueError, TypeError) as e:
            raise ValueError(f"Wiersz {nr}: {e}") from e
        wynik = dict(z, rekomendacja=najlepszy(w, wagi), ostrzezenie=" ".join(ostrzezenia(z, P, trakcja)))
        for n, v in w.items():
            wynik.update({f"{n}_co2_kg": v["co2_kg"], f"{n}_koszt_pln": v["koszt_pln"],
                          f"{n}_czas_dni": v["czas_dni"], f"{n}_na_czas": v["na_czas"],
                          f"{n}_dostepny": v["dostepny"]})
        wiersze.append(wynik)
    return pd.DataFrame(wiersze)


def scenariusz(df_wyniki, wariant_docelowy, min_km=0.0, trasy=None):
    """Co by było, gdyby zlecenia na wybranych trasach jechały wariantem docelowym.
    Bazą jest kolumna 'obecny_wariant' (domyślnie Drogowy). Zlecenia, które nie zmieściłyby się w terminie albo nie mają
    bocznicy (przy zmianie na kolej), zostają bez zmian."""
    baza = df_wyniki.get("obecny_wariant", pd.Series("Drogowy", index=df_wyniki.index)).fillna("Drogowy")
    wiersze, zmienione = [], 0
    for i, z in df_wyniki.iterrows():
        b = baza[i]
        trasa = f"{z['skad']} - {z['dokad']}"
        zmiana = (z["km_drogowe"] >= min_km and (not trasy or trasa in trasy)
                  and bool(z[f"{wariant_docelowy}_na_czas"]) and bool(z[f"{wariant_docelowy}_dostepny"]) and b != wariant_docelowy)
        nowy = wariant_docelowy if zmiana else b
        zmienione += zmiana
        wiersze.append(dict(id=z["id"], trasa=trasa, baza=b, scenariusz=nowy,
                            co2_baza=z[f"{b}_co2_kg"], co2_scen=z[f"{nowy}_co2_kg"],
                            koszt_baza=z[f"{b}_koszt_pln"], koszt_scen=z[f"{nowy}_koszt_pln"],
                            czas_baza=z[f"{b}_czas_dni"], czas_scen=z[f"{nowy}_czas_dni"]))
    return pd.DataFrame(wiersze), zmienione


def odchylenie_proc(nasze, referencyjne):
    """Odchylenie naszego wyniku od kalkulatora referencyjnego w %."""
    if not referencyjne:
        raise ValueError("Wartość referencyjna musi być różna od zera")
    return (nasze - referencyjne) / referencyjne * 100

