"""Oprawa graficzna aplikacji: CSS (jasny i ciemny motyw), baner z animowaną sceną, karty wyników z licznikami.
Wszystkie animacje są wyłączane przez preferencję systemową „ogranicz ruch” (reguły na końcu CSS)."""
from html import escape

CSS = """<style>
[data-testid="stExpander"] summary { min-height: 44px; }
@property --n { syntax: "<integer>"; inherits: false; initial-value: 0; }
:root { --akcent: #0f766e; --akcent-tlo: #d7efea; --cien: 0 6px 24px rgba(15, 60, 55, .10); }
@media (prefers-color-scheme: dark) { :root { --akcent: #5eead4; --akcent-tlo: #12332f; --cien: 0 6px 24px rgba(0, 0, 0, .45); } }

/* Tło: delikatna poświata w kolorze akcentu. */
[data-testid="stApp"] { background-image: radial-gradient(900px 420px at 8% -8%, color-mix(in srgb, var(--akcent) 14%, transparent), transparent 70%),
                                         radial-gradient(700px 380px at 100% 0%, color-mix(in srgb, var(--akcent) 9%, transparent), transparent 70%); background-attachment: fixed; }
[data-testid="stHeader"] { background: transparent; }

[data-testid="stMainBlockContainer"] { padding-top: 3.5rem !important; }

/* Wąskie ekrany: mniejszy nagłówek i marginesy, żeby słowa nie łamały się w środku. */
h1 { font-size: clamp(1.5rem, 6.5vw, 2.75rem) !important; overflow-wrap: break-word; hyphens: auto; }
@media (max-width: 480px) { [data-testid="stMainBlockContainer"] { padding-inline: .75rem !important; } .hero { padding-inline: 14px; } .hero p { font-size: .95rem; } }

/* Typografia */
h1 { font-weight: 800 !important; letter-spacing: -0.02em; }
h2, h3 { font-weight: 700 !important; letter-spacing: -0.01em; }

/* Baner z animowaną sceną: ciężarówka na drodze i pociąg na torach. */
.hero { position: relative; overflow: hidden; border-radius: 20px; margin: .25rem 0 1rem; padding: 18px 22px 84px;
        background-color: #0b3b36; background-image: linear-gradient(135deg, #0b3b36 0%, #0f766e 100%); color: #ffffff; box-shadow: var(--cien); }
.hero p { margin: 0; font-size: 1.05rem; max-width: 46rem; color: #ffffff; hyphens: auto; overflow-wrap: break-word; }
.hero .linia { position: absolute; left: 0; right: 0; height: 4px; }
.hero .droga { bottom: 14px; background: repeating-linear-gradient(90deg, #ffffff 0 22px, transparent 22px 44px); opacity: .55; animation: droga 1.2s linear infinite; }
.hero .tory  { bottom: 46px; background: repeating-linear-gradient(90deg, #a7f3d0 0 4px, transparent 4px 14px); height: 6px; opacity: .8; animation: droga 2.4s linear infinite; }
.hero svg { position: absolute; left: -140px; height: 34px; width: auto; }
.hero .ciezarowka { bottom: 18px; animation: jedz 9s linear infinite; }
.hero .pociag { bottom: 52px; animation: jedz 14s linear infinite 2s; }
.hero .kolo { transform-box: fill-box; transform-origin: center; animation: obrot .6s linear infinite; }
@keyframes jedz { from { left: -160px; } to { left: 100%; } }
@keyframes droga { from { background-position-x: 0; } to { background-position-x: -44px; } }
@keyframes obrot { to { transform: rotate(360deg); } }

/* Karty wyników z licznikami (CSS @property: liczba rośnie od 0 do wartości). */
.karty { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin: .5rem 0 1rem; }
.karta { position: relative; padding: 1rem 1.2rem 1rem 1.4rem; border-radius: 16px; overflow: hidden;
         background: color-mix(in srgb, currentColor 5%, transparent); border: 1px solid color-mix(in srgb, currentColor 14%, transparent);
         box-shadow: var(--cien); animation: wejscie .6s cubic-bezier(.2,.7,.2,1) backwards; transition: transform .25s ease, box-shadow .25s ease; }
.karta:nth-child(2) { animation-delay: .1s; } .karta:nth-child(3) { animation-delay: .2s; }
.karta:hover { transform: translateY(-3px); }
.karta::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 6px; background: var(--akcent); }
.karta .et { font-size: .85rem; opacity: .85; }
.karta .wart { font-size: 2rem; font-weight: 800; line-height: 1.2; color: var(--akcent); }
.karta .licz { --n: var(--cel); counter-reset: n var(--n); animation: licz 1.3s cubic-bezier(.2,.7,.2,1) backwards; }
.karta .licz::after { content: counter(n); }
.karta .jedn { font-size: .95rem; font-weight: 600; margin-left: .25rem; }
.ukryty { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
@keyframes licz { from { --n: 0; } to { --n: var(--cel); } }
@keyframes wejscie { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }

/* Kontenery, metryki, ostrzeżenia */
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] [data-testid="stSlider"]) { border-radius: 18px; box-shadow: var(--cien); }
[data-testid="stMetric"] { padding: .7rem 1rem; border-radius: 14px; border: 1px solid color-mix(in srgb, currentColor 14%, transparent); background: color-mix(in srgb, currentColor 4%, transparent); }
[data-testid="stAlert"] { border-radius: 14px; }
[data-testid="stElementContainer"]:not(:has(.vega-embed)) { animation: wejscie .5s ease backwards; }

/* Przyciski: zaokrąglone, z lekkim uniesieniem po najechaniu. */
button { border-radius: 999px !important; transition: transform .2s ease, box-shadow .2s ease, background-color .2s ease, border-color .2s ease !important; }
button:not([role="tab"]):not([disabled]):hover { transform: translateY(-2px); box-shadow: 0 6px 16px rgba(15, 60, 55, .22); border-color: var(--akcent) !important; }
button:not([role="tab"]):not([disabled]):active { transform: translateY(0); box-shadow: none; }
[data-baseweb="input"], [data-baseweb="select"] > div { border-radius: 12px !important; }

/* Zakładki jako „pigułki”. */
[data-baseweb="tab-list"] { gap: 6px; }
button[role="tab"] { padding: 0 1.1rem !important; }
button[role="tab"][aria-selected="true"] { background: var(--akcent-tlo) !important; }
[data-baseweb="tab-highlight"] { background-color: var(--akcent) !important; height: 3px !important; border-radius: 3px; }

/* „Ogranicz ruch”: scena stoi w miejscu, liczniki i wejścia bez animacji. */
@media (prefers-reduced-motion: reduce) {
  .hero .linia, .hero svg, .hero .kolo, .karta, .karta .licz, [data-testid="stElementContainer"] { animation: none !important; }
  .hero .ciezarowka { left: 18%; } .hero .pociag { left: 55%; }
  .karta:hover, button:hover { transform: none !important; }
  *, *::before, *::after, button { transition-duration: 0.01ms !important; transition-delay: 0s !important; }
}
</style>"""

_KOLA = '<circle class="kolo" cx="{x}" cy="{y}" r="4" fill="#0b3b36" stroke="#ffffff" stroke-width="2"/>'

# Dekoracyjna scena (aria-hidden): ciężarówka na drodze i pociąg towarowy na torach.
BANER = ("""<div class="hero"><p>Porównaj transport samochodowy, kolejowy, intermodalny, lotniczy i wodny: emisje CO₂e, koszt i czas dostawy w jednym miejscu.</p>
<div class="linia tory" aria-hidden="true"></div><div class="linia droga" aria-hidden="true"></div>
<svg class="pociag" viewBox="0 0 150 34" aria-hidden="true" focusable="false">
<rect x="0" y="4" width="34" height="22" rx="4" fill="#fbbf24"/><rect x="8" y="9" width="14" height="8" rx="2" fill="#0b3b36"/>
<rect x="38" y="8" width="34" height="18" rx="2" fill="#5eead4"/><rect x="76" y="8" width="34" height="18" rx="2" fill="#99f6e4"/><rect x="114" y="8" width="34" height="18" rx="2" fill="#5eead4"/>
""" + "".join(_KOLA.format(x=x, y=29) for x in (10, 26, 50, 62, 86, 98, 122, 138)) + """</svg>
<svg class="ciezarowka" viewBox="0 0 90 34" aria-hidden="true" focusable="false">
<rect x="0" y="2" width="56" height="24" rx="3" fill="#99f6e4"/><path d="M60 8h14l12 10v8H60z" fill="#fbbf24"/><rect x="66" y="11" width="10" height="7" rx="1" fill="#0b3b36"/>
""" + "".join(_KOLA.format(x=x, y=28) for x in (14, 28, 72)) + "</svg></div>")


def _liczba(v, jedn, opis):
    """Liczba z animowanym licznikiem CSS i tekstem dla czytników ekranu. Od 10 000 bez licznika (CSS nie grupuje cyfr)."""
    if abs(v) >= 10000:
        liczba = f"{abs(v):,}".replace(",", "\u00a0")
        return f'<div class="wart">{liczba}<span class="jedn">{jedn}</span></div>'
    return (f'<div class="wart"><span class="ukryty">{escape(opis)}</span>'
            f'<span class="licz" style="--cel:{abs(v)}" aria-hidden="true"></span><span class="jedn">{jedn}</span></div>')


def karty_samochodu(v):
    """Wynik transportu drogowego (CO₂e, koszt, czas): pokazywany jako pierwszy, przed porównaniem z innymi środkami."""
    czas = f"{v['czas_dni']:.1f}".replace(".", ",")
    co2, koszt = v["co2_kg"], v["koszt_pln"]
    return ('<div class="karty">'
            f'<div class="karta"><div class="et">CO₂e samochodem</div>{_liczba(round(co2), "kg CO₂e", f"{co2:,.0f} kg CO₂e")}</div>'
            f'<div class="karta"><div class="et">Koszt samochodem</div>{_liczba(round(koszt), "PLN", f"{koszt:,.0f} PLN")}</div>'
            f'<div class="karta"><div class="et">Czas samochodem</div><div class="wart">{czas} <span class="jedn">dnia</span></div></div>'
            '</div>')


def karty_wynikow(rekomendacja, w):
    """Trzy karty: rekomendacja, CO₂e rekomendowanego wariantu i różnica względem transportu drogowego.
    Wartości liczbowe są zapisane też tekstem dla czytników ekranu (licznik CSS jest tylko ozdobą)."""
    if not rekomendacja:
        return ""
    co2 = w[rekomendacja]["co2_kg"]
    if rekomendacja == "Drogowy":
        trzecia = _karta_dla_drogi(w)
    else:
        baza = w["Drogowy"]["co2_kg"]
        roznica = round((baza - co2) / baza * 100) if baza else 0
        etykieta = "mniej CO₂e niż drogowy" if roznica >= 0 else "więcej CO₂e niż drogowy"
        trzecia = f'<div class="karta"><div class="et">{etykieta}</div>{_liczba(roznica, "%", f"{abs(roznica)} procent")}</div>'
    return ('<div class="karty">'
            f'<div class="karta"><div class="et">Rekomendacja przy bieżących wagach</div><div class="wart">{escape(rekomendacja)}</div></div>'
            f'<div class="karta"><div class="et">CO₂e rekomendowanego wariantu</div>{_liczba(round(co2), "kg CO₂e", f"{co2:,.0f} kg CO₂e")}</div>'
            f'{trzecia}</div>')


def _karta_dla_drogi(w):
    """Gdy rekomendowana jest droga: o ile więcej CO₂e niż najczystszy wariant dostępny i w terminie."""
    mozliwe = {n: v["co2_kg"] for n, v in w.items() if v.get("dostepny", True) and v.get("na_czas", True)}
    mozliwe.setdefault("Drogowy", w["Drogowy"]["co2_kg"])
    najczystszy = min(mozliwe, key=mozliwe.get)
    nadmiar = round(w["Drogowy"]["co2_kg"] - mozliwe[najczystszy])
    if nadmiar <= 0:
        return '<div class="karta"><div class="et">Emisje</div><div class="wart">Najmniej CO₂e</div></div>'
    liczba = f"{nadmiar:,}".replace(",", "\u00a0")
    return (f'<div class="karta"><div class="et">więcej CO₂e niż wariant „{escape(najczystszy)}”</div>'
            f'<div class="wart">{liczba} kg <span class="jedn">CO₂e</span></div></div>')
