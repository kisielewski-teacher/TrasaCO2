@echo off
rem TrasaCO2: sprawdza, czego brakuje na komputerze, pyta o instalacje i uruchamia aplikacje.
rem Teksty bez polskich znakow celowo: cmd.exe psuje je zaleznie od strony kodowej.
setlocal
title TrasaCO2
cd /d "%~dp0"

rem Oficjalny instalator z python.org. Suma kontrolna pliku z poprawnym podpisem Python Software Foundation.
rem Zmienne TRASACO2_PYTHON_* sluza do testow.
set "PY_URL=https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.exe"
set "PY_SHA256=6151191bc5710e215e92edd214056313415330105e563c8028b78054539dabae"
if defined TRASACO2_PYTHON_URL set "PY_URL=%TRASACO2_PYTHON_URL%"
if defined TRASACO2_PYTHON_SHA256 set "PY_SHA256=%TRASACO2_PYTHON_SHA256%"
set "PY_INST=%TEMP%\trasaco2-python.exe"

if not exist "app.py" goto :nie_rozpakowano
if not exist "requirements.txt" goto :nie_rozpakowano

echo.
echo  TrasaCO2 - kalkulator sladu weglowego transportu
echo.
echo  [1/3] Szukam Pythona (3.10 lub nowszy)...
call :szukaj_pythona
if defined PY goto :python_jest

echo  Brak Pythona. Jest potrzebny do dzialania aplikacji.
echo  Moge pobrac go z python.org (ok. 32 MB) i zainstalowac tylko dla Twojego konta, bez hasla administratora.
choice /c TN /m " Zainstalowac Pythona teraz"
if errorlevel 2 goto :odmowa
echo  Pobieram instalator...
curl.exe -fL --retry 3 -o "%PY_INST%" "%PY_URL%"
if errorlevel 1 goto :recznie
certutil -hashfile "%PY_INST%" SHA256 | findstr /i /c:"%PY_SHA256%" >nul
if errorlevel 1 goto :zla_suma
echo  Instaluje Pythona. To moze potrwac kilka minut, nie zamykaj okien.
"%PY_INST%" /passive InstallAllUsers=0 PrependPath=1 Include_launcher=1 InstallLauncherAllUsers=0 Include_test=0
del "%PY_INST%" >nul 2>&1
call :szukaj_pythona
if not defined PY goto :recznie

:python_jest
echo  Python: OK
echo  [2/3] Sprawdzam biblioteki...
set "VPY=.venv\Scripts\python.exe"
"%VPY%" -c "import streamlit, pandas, altair, reportlab" >nul 2>&1
if not errorlevel 1 goto :biblioteki_sa

echo  Brakuje bibliotek (streamlit, pandas, reportlab).
echo  Pobiore je z internetu do folderu .venv obok tego pliku (kilkaset MB, kilka minut).
echo  Reszta komputera pozostanie bez zmian.
choice /c TN /m " Doinstalowac biblioteki"
if errorlevel 2 goto :odmowa
rem --clear naprawia tez folder .venv skopiowany z innego komputera
%PY% -m venv --clear .venv
if errorlevel 1 goto :blad_instalacji
"%VPY%" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto :blad_instalacji
"%VPY%" -c "import streamlit, pandas, altair, reportlab"
if errorlevel 1 goto :blad_instalacji

:biblioteki_sa
echo  Biblioteki: OK
echo  [3/3] Uruchamiam aplikacje. Za chwile otworzy sie przegladarka.
echo  Nie zamykaj tego okna. Aby zakonczyc, zamknij je.
echo.
"%VPY%" -m streamlit run app.py --server.address localhost --server.showEmailPrompt false %*
if errorlevel 1 goto :blad_startu
exit /b 0

:szukaj_pythona
set "PY="
call :sprawdz py -3
call :sprawdz python
for %%v in (314 313 312 311 310) do call :sprawdz "%LOCALAPPDATA%\Programs\Python\Python%%v\python.exe"
for %%v in (314 313 312 311 310) do call :sprawdz "%ProgramFiles%\Python%%v\python.exe"
exit /b 0

:sprawdz
if defined PY exit /b 0
%* -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set PY=%*
exit /b 0

:nie_rozpakowano
echo.
echo  Nie widze plikow aplikacji. Rozpakuj caly ZIP (prawy przycisk: "Wyodrebnij wszystkie")
echo  i uruchom uruchom.bat z rozpakowanego folderu.
goto :koniec_blad

:recznie
echo.
echo  Nie udalo sie zainstalowac automatycznie. Otwieram strone python.org:
echo  pobierz Pythona, przy instalacji zaznacz "Add python.exe to PATH" i uruchom ten plik ponownie.
start "" "https://www.python.org/downloads/windows/"
goto :koniec_blad

:zla_suma
del "%PY_INST%" >nul 2>&1
echo.
echo  Pobrany plik ma zla suma kontrolna, wiec go nie uruchamiam. Sprobuj ponownie pozniej
echo  albo zainstaluj Pythona samodzielnie z python.org.
goto :koniec_blad

:odmowa
echo.
echo  Nic nie zainstalowano. Bez tego aplikacja nie ruszy.
goto :koniec_blad

:blad_instalacji
echo.
echo  Instalacja sie nie udala (komunikat wyzej). Sprawdz internet i sprobuj ponownie.
echo  Jesli blad dotyczy zbyt dlugiej sciezki, przenies folder np. do C:\TrasaCO2.
goto :koniec_blad

:blad_startu
echo.
echo  Aplikacja zakonczyla sie bledem (komunikat wyzej).

:koniec_blad
echo.
pause
exit /b 1
