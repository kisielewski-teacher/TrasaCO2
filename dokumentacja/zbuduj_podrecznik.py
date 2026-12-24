"""Buduje PODRECZNIK_UCZNIA.pdf z PODRECZNIK_UCZNIA.md. Uruchomienie: python dokumentacja/zbuduj_podrecznik.py

Obsługuje to, czego używa podręcznik: nagłówki #/##/###, akapity, listy, tabele, cytat >, bloki ```, **pogrubienie** i `kod`.
Autor w metadanych PDF zostaje taki jak w dotychczasowym pliku (nie jest wpisany w kodzie)."""
import io
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

TU = Path(__file__).parent
sys.path.insert(0, str(TU.parent))

from pypdf import PdfReader  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import mm  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle  # noqa: E402

from trasaco2.report import _zarejestruj_fonty  # noqa: E402

SZEROKOSC = 174 * mm
TYTUL = "TrasaCO2: podręcznik ucznia"


def _wiersz(tekst):
    """Markdown w linii -> znaczniki ReportLab (treść eskejpowana)."""
    t = escape(tekst)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    t = re.sub(r"`([^`]+)`", r'<font name="DejaVu" color="#0b5a50">\1</font>', t)
    return re.sub(r"\*\*(.+?)\*\*", r'<font name="DejaVu-B">\1</font>', t)


def zbuduj(md, autor=""):
    _zarejestruj_fonty()
    n = ParagraphStyle("n", fontName="DejaVu", fontSize=10, leading=14, spaceAfter=4)
    style = {1: ParagraphStyle("h1", parent=n, fontName="DejaVu-B", fontSize=18, leading=23, spaceAfter=6),
             2: ParagraphStyle("h2", parent=n, fontName="DejaVu-B", fontSize=13, leading=17, spaceBefore=10, keepWithNext=1),
             3: ParagraphStyle("h3", parent=n, fontName="DejaVu-B", fontSize=11, spaceBefore=6, keepWithNext=1)}
    lista = ParagraphStyle("l", parent=n, leftIndent=16, firstLineIndent=-12, spaceAfter=2)
    cytat = ParagraphStyle("c", parent=n, leftIndent=10, borderPadding=6, backColor=colors.HexColor("#eef6ee"), spaceBefore=6, spaceAfter=10)
    komorka = ParagraphStyle("k", parent=n, fontSize=8.5, leading=11, spaceAfter=0)
    kod = ParagraphStyle("kod", parent=n, fontSize=8.5, leading=11, leftIndent=8, backColor=colors.HexColor("#f2f2f2"), borderPadding=4, spaceAfter=8)
    el, tabela, blok = [], [], None

    def zamknij_tabele():
        if not tabela:
            return
        ile = len(tabela[0])
        # szerokości proporcjonalne do najdłuższego tekstu w kolumnie, ale każda co najmniej 22 mm
        dlugosci = [min(60, max(len(w[i]) for w in tabela)) for i in range(ile)]
        wolne = SZEROKOSC - ile * 22 * mm
        szer = [22 * mm + wolne * d / sum(dlugosci) for d in dlugosci]
        dane = [[Paragraph(f'<font name="DejaVu-B">{_wiersz(k)}</font>' if i == 0 else _wiersz(k), komorka) for k in w] for i, w in enumerate(tabela)]
        t = Table(dane, colWidths=szer, repeatRows=1)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6efe6"))]))
        el.extend([t, Spacer(1, 6)])
        tabela.clear()

    for linia in md.splitlines():
        if linia.startswith("```"):
            if blok is None:
                blok = []
            else:
                el.append(Preformatted("\n".join(blok), kod))
                blok = None
            continue
        if blok is not None:
            blok.append(linia)
            continue
        if linia.startswith("|"):
            kom = [k.strip() for k in linia.strip().strip("|").split("|")]
            if not all(set(k) <= set("-: ") for k in kom):
                tabela.append(kom)
            continue
        zamknij_tabele()
        if not linia.strip():
            continue
        naglowek = re.match(r"(#{1,3}) (.*)", linia)
        if naglowek:
            el.append(Paragraph(_wiersz(naglowek[2]), style[len(naglowek[1])]))
        elif linia.startswith("> "):
            el.append(Paragraph(_wiersz(linia[2:]), cytat))
        elif linia.startswith("- "):
            el.append(Paragraph("• " + _wiersz(linia[2:]), lista))
        elif re.match(r"\d+\. ", linia):
            el.append(Paragraph(_wiersz(linia), lista))
        else:
            el.append(Paragraph(_wiersz(linia), n))
    zamknij_tabele()

    def stopka(c, dok):
        c.setFont("DejaVu", 8)
        c.drawString(18 * mm, 10 * mm, TYTUL)
        c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Strona {dok.page}")

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=15 * mm, bottomMargin=17 * mm,
                      title=TYTUL, author=autor).build(el, onFirstPage=stopka, onLaterPages=stopka)
    return buf.getvalue()


if __name__ == "__main__":
    cel = TU / "PODRECZNIK_UCZNIA.pdf"
    autor = (PdfReader(cel).metadata.author or "") if cel.exists() else ""
    cel.write_bytes(zbuduj((TU / "PODRECZNIK_UCZNIA.md").read_text(encoding="utf-8"), autor))
    print(f"Zapisano {cel} ({len(PdfReader(cel).pages)} stron)")
