"""Uruchamianie na cudzym komputerze: uruchom.bat i zgodność kodu ze starszym Pythonem."""
import io
import os
import shutil
import subprocess
import sys
import tokenize
from pathlib import Path

import pytest

KORZEN = Path(__file__).parent.parent
BAT = KORZEN / "uruchom.bat"
tylko_windows = pytest.mark.skipif(os.name != "nt", reason="uruchom.bat działa tylko w Windows")


@pytest.mark.skipif(not hasattr(tokenize, "FSTRING_START"), reason="tokeny f-stringów są od Pythona 3.12")
def test_fstringi_dzialaja_takze_przed_pythonem_312():
    """Python < 3.12 nie pozwala użyć w f-stringu tego samego cudzysłowu, który go otwiera (SyntaxError przy starcie)."""
    bledy = []
    for plik in [KORZEN / "app.py", *KORZEN.glob("trasaco2/*.py"), *KORZEN.glob("walidacja/*.py")]:
        otwarte = []
        for t in tokenize.generate_tokens(io.StringIO(plik.read_text(encoding="utf-8")).readline):
            if t.type in (tokenize.STRING, tokenize.FSTRING_START):
                cudzyslow = t.string.lstrip("rRbBfFuU")[0]
                if cudzyslow in otwarte:
                    bledy.append(f"{plik.name}:{t.start[0]}")
                if t.type == tokenize.FSTRING_START:
                    otwarte.append(cudzyslow)
            elif t.type == tokenize.FSTRING_END:
                otwarte.pop()
    assert not bledy


def test_bat_ma_konce_linii_windows_i_same_znaki_ascii():
    """cmd.exe gubi etykiety przy końcach LF, a polskie znaki psują się w zależności od strony kodowej."""
    dane = BAT.read_bytes()
    assert dane.isascii()
    assert dane.count(b"\r\n") == dane.count(b"\n")
    assert "*.bat text eol=crlf" in (KORZEN / ".gitattributes").read_text(encoding="utf-8")  # także w ZIP z GitHuba


def _uruchom(katalog, odpowiedzi, env=None):
    # Cały napis, a nie lista: cmd /s /c ""ścieżka"" to sposób Eksploratora, odporny na „&” w nazwie folderu.
    w = subprocess.run(f'cmd /d /s /c ""{katalog / "uruchom.bat"}""', input=odpowiedzi.encode(), capture_output=True,
                       env=env, timeout=120, cwd=katalog)
    return w.returncode, w.stdout.decode("ascii", "replace") + w.stderr.decode("ascii", "replace")


def _kopia(tmp_path, z_aplikacja=True):
    katalog = tmp_path / "Pobrane (1) & spacje"  # takie nazwy robi przeglądarka i psują źle napisane pliki bat
    katalog.mkdir()
    shutil.copy(BAT, katalog)
    if z_aplikacja:
        for nazwa in ("app.py", "requirements.txt"):
            shutil.copy(KORZEN / nazwa, katalog)
    return katalog


@tylko_windows
def test_uruchomiony_prosto_z_zip_prosi_o_rozpakowanie(tmp_path):
    kod, wyjscie = _uruchom(_kopia(tmp_path, z_aplikacja=False), "\n")
    assert kod == 1 and "Rozpakuj" in wyjscie


@tylko_windows
def test_bez_pythona_pyta_o_instalacje_i_szanuje_odmowe(tmp_path):
    system = os.environ["SystemRoot"]
    env = dict(os.environ, PATH=f"{system}\\System32", LOCALAPPDATA=str(tmp_path), ProgramFiles=str(tmp_path))
    kod, wyjscie = _uruchom(_kopia(tmp_path), "N\n", env)
    assert kod == 1 and "Zainstalowac Pythona" in wyjscie


@tylko_windows
def test_bez_bibliotek_pyta_i_po_odmowie_niczego_nie_tworzy(tmp_path):
    katalog = _kopia(tmp_path)
    env = dict(os.environ, PATH=str(Path(sys.base_prefix)) + os.pathsep + os.environ["PATH"])
    kod, wyjscie = _uruchom(katalog, "N\n", env)
    assert kod == 1 and "Doinstalowac biblioteki" in wyjscie
    assert not (katalog / ".venv").exists()
