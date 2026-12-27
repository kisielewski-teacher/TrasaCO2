"""Porównanie wyników kalkulatora z EcoTransIT World (https://www.ecotransit.org).

Jak używać:
1. Dla każdej trasy z `trasy_do_porownania.csv` policz w EcoTransIT przewóz drogowy i kolejowy (ładunek: masa z arkusza).
2. Wpisz do arkusza odległości, które podał EcoTransIT (km_drogowe, km_kolejowe), oraz jego wyniki CO2e (kg),
   najlepiej w ujęciu WTW (Well-to-Wheel). Użyj kilometrów z EcoTransIT, żeby różnica wynikała ze współczynników,
   a nie z odległości.
3. Uruchom: python walidacja/porownaj.py [--trakcja "elektryczna" | wszystkie] [--plik inny.csv]
   (szczegóły w INSTRUKCJA_ECOTRANSIT.md)
Wynik: odchylenie każdej trasy i średnia bezwzględna. Wpisz je do dokumentacji (zakładka „Źródła i walidacja”).
"""
import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from trasaco2 import model as M  # noqa: E402


def _liczba(tekst):
    tekst = (tekst or "").strip().replace(",", ".")
    return float(tekst) if tekst else None


def porownaj(sciezka, P, trakcja=M.TRAKCJA_DOMYSLNA):
    """Zwraca listę słowników: nasze wyniki, wyniki EcoTransIT i odchylenia [%] (None, gdy brak wyniku referencyjnego)."""
    wynik = []
    for nr, w in enumerate(csv.DictReader(open(sciezka, encoding="utf-8")), start=2):
        km, km_kol, masa = _liczba(w.get("km_drogowe")), _liczba(w.get("km_kolejowe")), _liczba(w.get("masa_t"))
        if not km or not masa:
            raise ValueError(f"Wiersz {nr} ({w.get('trasa')}): uzupełnij km_drogowe i masa_t")
        zl = dict(km_drogowe=km, masa_t=masa, km_kolejowe=km_kol)
        nasze = M.oblicz_warianty(zl, P, trakcja)
        rekord = dict(trasa=w["trasa"], nasz_drogowy_kg=nasze["Drogowy"]["co2_kg"], nasz_kolejowy_kg=nasze["Kolejowy"]["co2_kg"])
        for klucz, nasz in (("drogowy", rekord["nasz_drogowy_kg"]), ("kolejowy", rekord["nasz_kolejowy_kg"])):
            ref = _liczba(w.get(f"ecotransit_{klucz}_kg"))
            rekord[f"ecotransit_{klucz}_kg"] = ref
            rekord[f"odchylenie_{klucz}_proc"] = M.odchylenie_proc(nasz, ref) if ref else None
        wynik.append(rekord)
    return wynik


def podsumuj(wyniki):
    """Średnia bezwzględna i największe odchylenie dla każdego środka transportu."""
    s = {}
    for klucz in ("drogowy", "kolejowy"):
        d = [r[f"odchylenie_{klucz}_proc"] for r in wyniki if r[f"odchylenie_{klucz}_proc"] is not None]
        s[klucz] = dict(liczba=len(d), srednia_bezwzgledna_proc=sum(abs(x) for x in d) / len(d) if d else None,
                        maksimum_proc=max(d, key=abs) if d else None)
    return s


def wypisz(wyniki, trakcja):
    fmt = lambda v: "brak" if v is None else f"{v:+.1f}%"  # noqa: E731
    print(f"\n=== Trakcja kolejowa: {trakcja} ===")
    print(f"{'Trasa':24}{'Nasz drog.':>12}{'ET drog.':>12}{'Odch.':>9}{'Nasz kol.':>12}{'ET kol.':>12}{'Odch.':>9}")
    for r in wyniki:
        print(f"{r['trasa']:24}{r['nasz_drogowy_kg']:12.0f}{r['ecotransit_drogowy_kg'] or 0:12.0f}{fmt(r['odchylenie_drogowy_proc']):>9}"
              f"{r['nasz_kolejowy_kg']:12.0f}{r['ecotransit_kolejowy_kg'] or 0:12.0f}{fmt(r['odchylenie_kolejowy_proc']):>9}")
    for klucz, s in podsumuj(wyniki).items():
        if s["liczba"]:
            print(f"{klucz}: {s['liczba']} tras, średnia bezwzględna {s['srednia_bezwzgledna_proc']:.1f}%, największe {s['maksimum_proc']:+.1f}%")
        else:
            print(f"{klucz}: brak wyników z EcoTransIT do porównania")


def main():
    if hasattr(sys.stdout, "reconfigure"):   # Windows z cp1250 nie ma znaku ₂
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plik", default=str(Path(__file__).with_name("trasy_do_porownania.csv")))
    ap.add_argument("--trakcja", default=M.TRAKCJA_DOMYSLNA, choices=[*M.TRAKCJE, "wszystkie"])
    a = ap.parse_args()
    P, _ = M.wczytaj_parametry()
    try:
        for t in (M.TRAKCJE if a.trakcja == "wszystkie" else [a.trakcja]):
            wypisz(porownaj(a.plik, P, t), t)
    except ValueError as e:
        print(f"BŁĄD: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
