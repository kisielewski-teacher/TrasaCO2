"""Plan B na prezentację: zrzuty kolejnych kroków pokazu i raport PDF w folderze zrzuty_pokazu/.

Uruchomienie: python dokumentacja/zrzuty_pokazu.py (wymaga Edge i Node.js; działa bez internetu, gdy playwright-core
został już raz pobrany przez testy). Zrzuty robi się od nowa po każdej zmianie aplikacji."""
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

KORZEN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KORZEN / "testy"))
from uruchom_testy import EDGE, przygotuj_playwright, wolny_port  # noqa: E402

CEL = KORZEN / "zrzuty_pokazu"


def main():
    modul = przygotuj_playwright()
    CEL.mkdir(exist_ok=True)
    port = wolny_port()
    serwer = subprocess.Popen([sys.executable, "-m", "streamlit", "run", str(KORZEN / "app.py"), "--server.port", str(port),
                               "--server.headless", "true", "--browser.gatherUsageStats", "false"], cwd=KORZEN,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        adres = f"http://localhost:{port}/"
        for _ in range(60):
            try:
                urllib.request.urlopen(adres + "_stcore/health", timeout=1)
                break
            except OSError:
                time.sleep(1)
        env = dict(os.environ, NODE_PATH=str(modul), APP_URL=adres, EDGE_PATH=str(EDGE))
        subprocess.run(["node", str(Path(__file__).with_suffix(".js")), str(CEL)], env=env, check=True, timeout=300)
    finally:
        serwer.terminate()
        serwer.wait(timeout=20)
    print(f"Gotowe: {CEL}")


if __name__ == "__main__":
    main()
