"""Jeden plik TrasaCO2.bat: ma w sobie projekt, sam go rozpakowuje i uruchamia uruchom.bat."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

KORZEN = Path(__file__).parent.parent
tylko_windows = pytest.mark.skipif(os.name != "nt", reason="plik bat działa tylko w Windows")


@pytest.fixture
def instalator(tmp_path):
    sys.path.insert(0, str(KORZEN))
    from zbuduj_instalator import zbuduj
    katalog = tmp_path / "Pobrane (1) & spacje"
    katalog.mkdir()
    return zbuduj(katalog / "TrasaCO2.bat")


def _uruchom(bat, cel, env_dodatkowe):
    env = dict(os.environ, TRASACO2_FOLDER=str(cel), **env_dodatkowe)
    w = subprocess.run(f'cmd /d /s /c ""{bat}""', input=b"", capture_output=True, env=env, timeout=120, cwd=bat.parent)
    return w.returncode, w.stdout.decode("ascii", "replace") + w.stderr.decode("ascii", "replace")


def test_instalator_to_plik_ascii_z_koncami_linii_windows(instalator):
    dane = instalator.read_bytes()
    assert dane.isascii() and dane.count(b"\r\n") == dane.count(b"\n")


@tylko_windows
def test_rozpakowuje_tylko_to_czego_trzeba_i_instaluje_biblioteki(instalator, tmp_path):
    cel = tmp_path / "cel z spacja & znakiem"
    sciezka = str(Path(sys.base_prefix)) + os.pathsep + os.environ["PATH"]
    kod, wyjscie = _uruchom(instalator, cel, {"PATH": sciezka, "PIP_NO_INDEX": "1"})  # pip bez sieci: test niczego nie pobiera
    assert kod == 1 and "Instaluje biblioteki" in wyjscie, wyjscie
    for nazwa in ("app.py", "uruchom.bat", "requirements.txt", "przyklad_zlecen.csv", ".streamlit/config.toml",
                  "trasaco2/model.py", "trasaco2/data/parametry.csv", "trasaco2/fonts",
                  "dokumentacja/instrukcja.md", "dokumentacja/metodyka.md", "dokumentacja/dla_komisji.md"):
        assert (cel / nazwa).exists(), nazwa
    for plik in cel.rglob("*"):
        if plik.is_file() and ".venv" not in plik.parts:
            assert plik.read_bytes() == (KORZEN / plik.relative_to(cel)).read_bytes(), plik
    for nazwa in ("testy", "ToDo.md", "dokumentacja/karta_projektu.md", "dokumentacja/regulamin.md"):
        assert not (cel / nazwa).exists(), nazwa  # robocze dokumenty autora nie trafiają do odbiorcy


@tylko_windows
def test_ponowne_uruchomienie_aktualizuje_pliki_i_nie_rusza_bibliotek(instalator, tmp_path):
    cel = tmp_path / "cel"
    (cel / ".venv").mkdir(parents=True)
    (cel / ".venv" / "slad.txt").write_text("x")
    (cel / "app.py").write_text("stara wersja")
    system = os.environ["SystemRoot"]
    env = {"PATH": f"{system}\\System32;{system}\\System32\\WindowsPowerShell\\v1.0",
           "LOCALAPPDATA": str(tmp_path), "ProgramFiles": str(tmp_path), "TEMP": str(tmp_path),
           # Zamiast instalatora z python.org nieistniejący plik: test niczego nie pobiera ani nie instaluje.
           "TRASACO2_PYTHON_URL": (tmp_path / "brak.exe").as_uri()}
    kod, wyjscie = _uruchom(instalator, cel, env)
    assert kod == 1 and "Pobieram instalator" in wyjscie, wyjscie
    assert (cel / "app.py").read_bytes() == (KORZEN / "app.py").read_bytes()
    assert (cel / ".venv" / "slad.txt").exists()
