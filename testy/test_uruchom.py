"""Uruchamianie na cudzym komputerze: uruchom.bat i zgodność kodu ze starszym Pythonem."""
import hashlib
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
def test_bez_bibliotek_instaluje_je_od_razu_bez_pytania(tmp_path):
    katalog = _kopia(tmp_path)
    # PIP_NO_INDEX: pip nie sięga do sieci i od razu kończy się błędem, więc test niczego nie pobiera.
    env = dict(os.environ, PATH=str(Path(sys.base_prefix)) + os.pathsep + os.environ["PATH"], PIP_NO_INDEX="1")
    kod, wyjscie = _uruchom(katalog, "", env)
    assert kod == 1 and "Instaluje biblioteki" in wyjscie, wyjscie
    assert (katalog / ".venv").exists() and "Instalacja sie nie udala" in wyjscie


def test_plik_o_nic_nie_pyta():
    assert "choice" not in BAT.read_text(encoding="ascii").lower()


def _bez_pythona(tmp_path, instalator, suma):
    """Komputer bez Pythona; zamiast pobierać z python.org bierze wskazany plik (curl obsługuje adresy file://)."""
    system = os.environ["SystemRoot"]
    return dict(os.environ, PATH=f"{system}\\System32", LOCALAPPDATA=str(tmp_path), ProgramFiles=str(tmp_path), TEMP=str(tmp_path),
                TRASACO2_PYTHON_URL=instalator.as_uri(), TRASACO2_PYTHON_SHA256=suma)


def _udawany_instalator(tmp_path):
    """Nieszkodliwy program systemowy w roli instalatora: z parametrami instalatora tylko zwraca błąd."""
    plik = tmp_path / "udawany.exe"
    shutil.copy(Path(os.environ["SystemRoot"]) / "System32" / "whoami.exe", plik)
    return plik


def test_instalator_pythona_jest_z_python_org_z_suma_kontrolna():
    tekst = BAT.read_text(encoding="ascii")
    assert "https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.exe" in tekst
    assert "6151191bc5710e215e92edd214056313415330105e563c8028b78054539dabae" in tekst
    assert "PrependPath=1" in tekst and "InstallAllUsers=0" in tekst  # bez praw administratora


@tylko_windows
def test_plik_ze_zla_suma_kontrolna_nie_jest_uruchamiany(tmp_path):
    env = _bez_pythona(tmp_path, _udawany_instalator(tmp_path), "0" * 64)
    kod, wyjscie = _uruchom(_kopia(tmp_path), "", env)
    assert kod == 1 and "suma kontrolna" in wyjscie and "Instaluje Pythona" not in wyjscie, wyjscie


@tylko_windows
def test_po_zgodzie_pobiera_sprawdza_i_uruchamia_instalator(tmp_path):
    plik = _udawany_instalator(tmp_path)
    env = _bez_pythona(tmp_path, plik, hashlib.sha256(plik.read_bytes()).hexdigest())
    kod, wyjscie = _uruchom(_kopia(tmp_path), "", env)
    assert kod == 1 and "Instaluje Pythona" in wyjscie, wyjscie
    assert "Nie udalo sie zainstalowac" in wyjscie  # udawany instalator nic nie instaluje, więc plik to zauważa


def test_plik_nie_otwiera_przegladarki_przy_bledzie():
    assert 'start "" "http' not in BAT.read_text(encoding="ascii")
