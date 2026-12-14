"""Buduje dist/TrasaCO2.bat: jeden plik do rozdania, z projektem w środku. Użycie: python zbuduj_instalator.py

Odbiorca klika go dwa razy, a plik rozpakowuje projekt do %LOCALAPPDATA%\\TrasaCO2 i uruchamia uruchom.bat.
Nie pobiera niczego z GitHuba, więc działa także przy prywatnym repozytorium. Po każdej zmianie w aplikacji trzeba zbudować go od nowa.
"""
import base64
import io
import zipfile
from pathlib import Path

KORZEN = Path(__file__).parent
ZNACZNIK = ":::ZIP:::"
# Tylko to, czego potrzebuje działająca aplikacja: bez testów, ToDo i roboczych dokumentów (Karta Projektu, projekty regulaminu).
PLIKI = ["app.py", "uruchom.bat", "requirements.txt", "przyklad_zlecen.csv", ".streamlit/config.toml",
         "dokumentacja/instrukcja.md", "dokumentacja/metodyka.md", "dokumentacja/dla_komisji.md"]

# Teksty bez polskich znaków, jak w uruchom.bat. PowerShell tylko czyta ten plik i rozpakowuje to, co jest po znaczniku.
SKRYPT = r'''@echo off
setlocal
title TrasaCO2
if not defined TRASACO2_FOLDER set "TRASACO2_FOLDER=%LOCALAPPDATA%\TrasaCO2"
set "TRASACO2_PLIK=%~f0"
echo.
echo  Rozpakowuje TrasaCO2 do folderu:
echo  "%TRASACO2_FOLDER%"
powershell -NoProfile -Command "$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem; $t=[IO.File]::ReadAllText($env:TRASACO2_PLIK); $b=[Convert]::FromBase64String($t.Substring($t.LastIndexOf('@ZNACZNIK@')+@DLUGOSC@)); $z=New-Object IO.Compression.ZipArchive (New-Object IO.MemoryStream(,$b)); foreach($e in $z.Entries){$p=Join-Path $env:TRASACO2_FOLDER $e.FullName; [void][IO.Directory]::CreateDirectory((Split-Path $p)); [IO.Compression.ZipFileExtensions]::ExtractToFile($e,$p,$true)}"
if errorlevel 1 goto :blad
call "%TRASACO2_FOLDER%\uruchom.bat" %*
exit /b %errorlevel%

:blad
echo.
echo  Nie udalo sie rozpakowac (komunikat wyzej). Pobierz plik jeszcze raz.
echo.
pause
exit /b 1
'''


def lista_plikow():
    pakiet = [p.relative_to(KORZEN).as_posix() for p in (KORZEN / "trasaco2").rglob("*")
              if p.is_file() and "__pycache__" not in p.parts]
    return PLIKI + sorted(pakiet)


def zbuduj(cel=KORZEN / "dist" / "TrasaCO2.bat"):
    bufor = io.BytesIO()
    with zipfile.ZipFile(bufor, "w", zipfile.ZIP_DEFLATED) as z:
        for nazwa in lista_plikow():
            z.write(KORZEN / nazwa, nazwa)
    dane = base64.encodebytes(bufor.getvalue()).decode("ascii")
    skrypt = SKRYPT.replace("@ZNACZNIK@", ZNACZNIK).replace("@DLUGOSC@", str(len(ZNACZNIK)))
    cel = Path(cel)
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_bytes(f"{skrypt}{ZNACZNIK}\n{dane}".replace("\n", "\r\n").encode("ascii"))
    return cel


if __name__ == "__main__":
    plik = zbuduj()
    print(f"Zbudowano {plik} ({plik.stat().st_size / 1024:.0f} KB)")
