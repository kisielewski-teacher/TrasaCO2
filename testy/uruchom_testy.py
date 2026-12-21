"""Jedno polecenie do wszystkich testów: python testy/uruchom_testy.py [--bez-przegladarki]

Równolegle uruchamia:
  1. pytest (logika, aplikacja Streamlit przez AppTest, PDF),
  2. test w Edge w dwóch procesach (CZESC=A i CZESC=B), każdy z własnym serwerem Streamlit na wolnym porcie + testy/przegladarka.js (playwright-core),
  3. krótszy test w Firefoksie (testy/firefox.js).
playwright-core jest pobierany do katalogu tymczasowego (nic nie jest instalowane w systemie).
Serwer jest zawsze zatrzymywany na końcu. Kod wyjścia: 0 = wszystko zielone.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parent.parent
EDGE = Path(os.environ.get("EDGE_PATH", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"))
NARZEDZIA = Path(tempfile.gettempdir()) / "trasaco2_narzedzia"
ZRZUTY = Path(tempfile.gettempdir()) / "trasaco2_zrzuty"


def wolny_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pytest_zestaw():
    p = subprocess.run([sys.executable, "-m", "pytest", str(KORZEN / "testy"), "-q"], cwd=KORZEN,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout + p.stderr


def przygotuj_playwright():
    """Zwraca katalog node_modules z playwright-core (pobiera do katalogu tymczasowego, jeśli go nie ma)."""
    modul = NARZEDZIA / "node_modules"
    if (modul / "playwright-core").exists():
        return modul
    npm = shutil.which("npm")
    if not npm:
        raise RuntimeError("Brak npm (Node.js): nie da się pobrać playwright-core")
    NARZEDZIA.mkdir(parents=True, exist_ok=True)
    subprocess.run([npm, "init", "-y"], cwd=NARZEDZIA, capture_output=True, check=True)
    subprocess.run([npm, "install", "playwright-core"], cwd=NARZEDZIA, capture_output=True, check=True)
    return modul


def przygotuj_firefoksa(modul):
    """Pobiera Firefoksa Playwright do katalogu tymczasowego (nic nie jest instalowane w systemie)."""
    katalog = NARZEDZIA / "przegladarki"
    if katalog.exists() and any(katalog.glob("firefox-*")):
        return
    env = dict(os.environ, PLAYWRIGHT_BROWSERS_PATH=str(katalog))
    # Nowsze playwright-core nie mają cli.js, więc pobieranie idzie przez npx w tej samej wersji co zainstalowany playwright-core.
    wersja = json.loads((modul / "playwright-core" / "package.json").read_text(encoding="utf-8"))["version"]
    subprocess.run([shutil.which("npx"), "--yes", f"playwright@{wersja}", "install", "firefox"],
                   env=env, capture_output=True, check=True, timeout=600)


def przegladarka_zestaw(silnik="edge", czesc=""):
    if silnik == "edge" and not EDGE.exists():
        return 1, f"Nie znaleziono Edge: {EDGE} (ustaw EDGE_PATH albo uruchom z --bez-przegladarki)"
    node = shutil.which("node")
    if not node:
        return 1, "Brak Node.js"
    try:
        modul = przygotuj_playwright()
        if silnik == "firefox":
            przygotuj_firefoksa(modul)
    except Exception as e:  # noqa: BLE001
        return 1, f"Nie udało się przygotować playwright-core: {e}"
    port = wolny_port()
    log = tempfile.TemporaryFile()
    serwer = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "app.py", "--server.port", str(port), "--server.headless", "true",
         "--browser.gatherUsageStats", "false"], cwd=KORZEN, stdout=log, stderr=subprocess.STDOUT)
    try:
        adres = f"http://localhost:{port}/"
        for _ in range(60):
            if serwer.poll() is not None:
                return 1, "Serwer Streamlit zakończył się od razu (sprawdź, czy streamlit jest zainstalowany)"
            try:
                urllib.request.urlopen(adres, timeout=2)
                break
            except OSError:
                time.sleep(0.5)
        else:
            return 1, "Serwer Streamlit nie wystartował w 30 s"
        ZRZUTY.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, NODE_PATH=str(modul), APP_URL=adres, EDGE_PATH=str(EDGE),
                   PLAYWRIGHT_BROWSERS_PATH=str(NARZEDZIA / "przegladarki"), CZESC=czesc)
        skrypt = "firefox.js" if silnik == "firefox" else "przegladarka.js"
        p = subprocess.run([node, str(KORZEN / "testy" / skrypt), str(ZRZUTY)], cwd=KORZEN, env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
        return p.returncode, p.stdout + p.stderr + f"\nZrzuty ekranu: {ZRZUTY}"
    except subprocess.TimeoutExpired:
        return 1, "Test przeglądarkowy przekroczył 15 minut"
    finally:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(serwer.pid)], capture_output=True)
        else:
            serwer.terminate()
        serwer.wait(timeout=15)
        log.close()


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    bez_przegladarki = "--bez-przegladarki" in sys.argv
    start = time.time()
    shutil.rmtree(ZRZUTY, ignore_errors=True)
    with ThreadPoolExecutor(max_workers=4) as ex:
        f1 = ex.submit(pytest_zestaw)
        # Edge w dwóch procesach (każdy z własnym serwerem), bo to najdłuższa część zestawu
        przegladarki = [] if bez_przegladarki else [
            ("Edge A (układ, kontrast, klawiatura)", ex.submit(przegladarka_zestaw, "edge", "A")),
            ("Edge B (czcionka, ruch, dotyk, XSS, łącze)", ex.submit(przegladarka_zestaw, "edge", "B")),
            ("Firefox (przeglądarka)", ex.submit(przegladarka_zestaw, "firefox"))]
        wyniki = [("pytest (logika, aplikacja, PDF)", *f1.result())]
        wyniki += [(nazwa, *f.result()) for nazwa, f in przegladarki]
    kod = 0
    for nazwa, rc, tekst in wyniki:
        print(f"\n===== {nazwa}: {'OK' if rc == 0 else 'BŁĄD'} =====")
        print(tekst if rc != 0 or os.environ.get("TRASACO2_PELNY") else "\n".join(tekst.strip().splitlines()[-4:]))
        kod |= rc != 0
    print(f"\n{'WSZYSTKO ZIELONE' if kod == 0 else 'SĄ BŁĘDY'} ({time.time() - start:.0f} s)")
    if bez_przegladarki:
        print("Pominięto test w przeglądarce (--bez-przegladarki).")
    return kod


if __name__ == "__main__":
    sys.exit(main())
