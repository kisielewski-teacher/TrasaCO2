"""Mapa trasy jako lokalnie rysowany SVG (bez kafelków z internetu): obrys Polski, przebieg drogowy i kolejowy.

Obrys: Natural Earth 1:50m (domena publiczna). Przebiegi: OpenStreetMap (ODbL) przez OSRM i OpenRailRouting."""
import json
import math
from functools import lru_cache
from html import escape
from pathlib import Path

DANE = Path(__file__).parent / "data"
SZEROKOSC, MARGINES, LEGENDA = 600, 16, 40
MAKS_WYSOKOSC = 700
# Styl linii: kolej jest przerywana, żeby nie rozróżniać tras samym kolorem; oba kolory mają kontrast na jasnym i ciemnym tle.
STYLE = {"droga": ('#0f8a7e', ""), "kolej": ('#d9580a', ' stroke-dasharray="12 7"')}


def _wczytaj(nazwa):
    return json.loads((DANE / nazwa).read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def obrys():
    return _wczytaj("polska.json")


@lru_cache(maxsize=None)
def przyklad():
    """Zapisany przebieg trasy z przycisku „Pokaż przykład” (Gdańsk – Wrocław), żeby pokaz działał bez sieci."""
    return _wczytaj("przyklad_trasa.json")


def _czysty(trasa):
    """Lista [szer., dł.] albo None, gdy przebieg jest pusty lub uszkodzony."""
    try:
        punkty = [(float(la), float(lo)) for la, lo in trasa]
    except (TypeError, ValueError):
        return None
    if len(punkty) < 2 or not all(abs(la) <= 90 and abs(lo) <= 180 for la, lo in punkty):   # NaN też nie przejdzie
        return None
    return punkty


def svg_mapy(skad, dokad, droga, kolej):
    """HTML z rysunkiem mapy w jednej linii (inaczej Markdown w Streamlit rozrywa blok). Pusty napis, gdy nie ma czego rysować."""
    trasy = {k: v for k, v in (("droga", _czysty(droga)), ("kolej", _czysty(kolej))) if v}
    if not trasy:
        return ""
    wszystko = [tuple(p) for p in obrys()] + [p for t in trasy.values() for p in t]
    k = math.cos(math.radians(sum(la for la, _ in wszystko) / len(wszystko)))   # skrócenie stopnia długości
    x0, x1 = min(lo for _, lo in wszystko) * k, max(lo for _, lo in wszystko) * k
    y0, y1 = min(la for la, _ in wszystko), max(la for la, _ in wszystko)
    skala = min((SZEROKOSC - 2 * MARGINES) / ((x1 - x0) or 1), (MAKS_WYSOKOSC - 2 * MARGINES) / ((y1 - y0) or 1))
    lewy = (SZEROKOSC - (x1 - x0) * skala) / 2
    wysokosc = round((y1 - y0) * skala + 2 * MARGINES)

    def xy(p):
        return lewy + (p[1] * k - x0) * skala, MARGINES + (y1 - p[0]) * skala

    def lista(punkty):
        return " ".join("{:.1f},{:.1f}".format(*xy(p)) for p in punkty)

    opis = f"Mapa trasy {skad} – {dokad}: " + " i ".join({"droga": "przebieg drogowy", "kolej": "przebieg kolejowy"}[n] for n in trasy)
    el = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SZEROKOSC} {wysokosc + LEGENDA}" role="img" aria-label="{escape(opis)}" '
          'style="display:block;width:100%;max-width:520px;height:auto;margin:0 auto">',
          f'<polygon points="{lista(obrys())}" fill="currentColor" fill-opacity="0.06" stroke="currentColor" stroke-opacity="0.55" stroke-width="1.5"/>']
    for nazwa, punkty in trasy.items():
        kolor, kreski = STYLE[nazwa]
        el.append(f'<polyline class="{nazwa}" points="{lista(punkty)}" fill="none" stroke="{kolor}" stroke-width="5" stroke-linejoin="round"{kreski}/>')
    glowna = next(iter(trasy.values()))
    for miasto, punkt in ((skad, glowna[0]), (dokad, glowna[-1])):
        x, y = xy(punkt)
        kotwica, dx = ("end", -12) if x > SZEROKOSC * 0.6 else ("start", 12)
        el.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="currentColor"/>')
        el.append(f'<text x="{x + dx:.1f}" y="{y + 7:.1f}" text-anchor="{kotwica}" font-size="22" font-weight="700" fill="currentColor">{escape(str(miasto))}</text>')
    for i, nazwa in enumerate(trasy):
        x, y = MARGINES + i * 180, wysokosc + LEGENDA / 2
        kolor, kreski = STYLE[nazwa]
        el.append(f'<line x1="{x}" y1="{y}" x2="{x + 48}" y2="{y}" stroke="{kolor}" stroke-width="5"{kreski}/>')
        el.append(f'<text x="{x + 58}" y="{y + 7}" font-size="21" fill="currentColor">{nazwa}</text>')
    el.append("</svg>")
    podpis = '<p style="text-align:center;font-size:.8rem;opacity:.8">Trasy: © autorzy OpenStreetMap. Obrys: Natural Earth.</p>'
    return '<div class="mapa-trasy">' + "".join(el).replace("\n", " ") + podpis + "</div>"
