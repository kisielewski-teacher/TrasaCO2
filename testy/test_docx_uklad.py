"""Wygląd dokumentu Word (sprawdzony w Wordzie): liczby do prawej, nagłówek tabeli wyróżniony, odstęp od krawędzi komórek, zwarte punkty."""
import io
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).parent.parent))
from trasaco2 import report as R  # noqa: E402

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MD = "# T\n\n| Nazwa | Ilość |\n| --- | ---: |\n| a | 1,5 |\n\n- punkt\n"


def dokument():
    with zipfile.ZipFile(io.BytesIO(R.markdown_do_docx(MD))) as z:
        return ET.fromstring(z.read("word/document.xml"))


def wyrownanie(komorka):
    jc = komorka.find(f"{W}p/{W}pPr/{W}jc")
    return None if jc is None else jc.get(W + "val")


def test_kolumny_liczbowe_wg_separatora_sa_do_prawej():
    for wiersz in dokument().iter(W + "tr"):
        lewa, prawa = wiersz.findall(W + "tc")
        assert wyrownanie(lewa) is None and wyrownanie(prawa) == "right"


def test_naglowek_ma_tlo_i_powtarza_sie_na_kolejnej_stronie():
    wiersze = list(dokument().iter(W + "tr"))
    assert wiersze[0].find(f"{W}tc/{W}tcPr/{W}shd") is not None and wiersze[0].find(f"{W}trPr/{W}tblHeader") is not None
    assert wiersze[1].find(f"{W}tc/{W}tcPr/{W}shd") is None


def test_komorki_maja_margines():
    assert next(dokument().iter(W + "tblCellMar")).find(W + "left").get(W + "w") != "0"


def test_punkty_maja_maly_odstep():
    p = next(p for p in dokument().iter(W + "p") if "punkt" in "".join(t.text for t in p.iter(W + "t")))
    assert int(p.find(f"{W}pPr/{W}spacing").get(W + "after")) <= 60
