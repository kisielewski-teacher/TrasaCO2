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


def _trasy(droga, kolej):
    return {k: v for k, v in (("droga", _czysty(droga)), ("kolej", _czysty(kolej))) if v}


def _uklad(trasy, szerokosc, maks_wysokosc, margines):
    """(funkcja punkt [szer., dł.] -> (x, y) z północą u góry, wysokość mapy). Wspólne dla ekranu i PDF."""
    wszystko = [tuple(p) for p in obrys()] + [p for t in trasy.values() for p in t]
    k = math.cos(math.radians(sum(la for la, _ in wszystko) / len(wszystko)))   # skrócenie stopnia długości
    x0, x1 = min(lo for _, lo in wszystko) * k, max(lo for _, lo in wszystko) * k
    y0, y1 = min(la for la, _ in wszystko), max(la for la, _ in wszystko)
    skala = min((szerokosc - 2 * margines) / ((x1 - x0) or 1), (maks_wysokosc - 2 * margines) / ((y1 - y0) or 1))
    lewy = (szerokosc - (x1 - x0) * skala) / 2
    return (lambda p: (lewy + (p[1] * k - x0) * skala, margines + (y1 - p[0]) * skala)), round((y1 - y0) * skala + 2 * margines)


def svg_mapy(skad, dokad, droga, kolej):
    """HTML z rysunkiem mapy w jednej linii (inaczej Markdown w Streamlit rozrywa blok). Pusty napis, gdy nie ma czego rysować."""
    trasy = _trasy(droga, kolej)
    if not trasy:
        return ""
    xy, wysokosc = _uklad(trasy, SZEROKOSC, MAKS_WYSOKOSC, MARGINES)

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


def rysunek_pdf(skad, dokad, droga, kolej, szerokosc=420, maks_wysokosc=270):
    """Ta sama mapa jako rysunek ReportLab (wektorowy) do raportu PDF. None, gdy nie ma czego rysować."""
    from reportlab.graphics.shapes import Circle, Drawing, Line, PolyLine, Polygon, String
    from reportlab.lib import colors

    trasy = _trasy(droga, kolej)
    if not trasy:
        return None
    legenda, margines = 18, 10
    xy, wysokosc = _uklad(trasy, szerokosc, maks_wysokosc - legenda, margines)
    calosc = wysokosc + legenda
    d = Drawing(szerokosc, calosc)
    d.hAlign = "CENTER"

    def w_pdf(p):   # w PDF oś Y rośnie w górę
        x, y = xy(p)
        return x, calosc - y

    def styl(nazwa):
        kolor, kreski = STYLE[nazwa]
        return dict(strokeColor=colors.HexColor(kolor), strokeWidth=2.2, strokeDashArray=[6, 4] if kreski else None)

    d.add(Polygon([v for p in obrys() for v in w_pdf(p)], fillColor=colors.HexColor("#f4f4f4"), strokeColor=colors.grey, strokeWidth=0.7))
    for nazwa, punkty in trasy.items():
        d.add(PolyLine([v for p in punkty for v in w_pdf(p)], strokeLineJoin=1, **styl(nazwa)))
    glowna = next(iter(trasy.values()))
    for miasto, punkt in ((skad, glowna[0]), (dokad, glowna[-1])):
        x, y = w_pdf(punkt)
        kotwica, dx = ("end", -7) if x > szerokosc * 0.6 else ("start", 7)
        d.add(Circle(x, y, 3.5, fillColor=colors.black, strokeColor=None))
        d.add(String(x + dx, y - 3.5, str(miasto), fontName="DejaVu-B", fontSize=10, textAnchor=kotwica))
    for i, nazwa in enumerate(trasy):
        x = margines + i * 100
        d.add(Line(x, 6, x + 28, 6, **styl(nazwa)))
        d.add(String(x + 34, 3, nazwa, fontName="DejaVu", fontSize=9))
    return d
