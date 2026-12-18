"""AI fordító – egyszerű webes alkalmazás, amely a Google Gemini modellel fordít szöveget.

Nincs szükség külső csomagra, csak a Python beépített moduljaira.

Indítás:
    1. a kulcsot írd a .env fájlba:  GEMINI_API_KEY=...   (ingyenes kulcs: https://aistudio.google.com/apikey)
    2. python szerver.py
majd böngészőben: http://localhost:8000
"""

import json
import os
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MAPPA = Path(__file__).parent


def env_betoltes(fajl: Path) -> None:
    """Beolvassa a KULCS=ERTEK sorokat a .env fájlból a környezeti változók közé.

    A már beállított környezeti változót nem írja felül. Üres és # kezdetű sorokat kihagyja.
    """
    if not fajl.exists():
        return
    for sor in fajl.read_text(encoding="utf-8").splitlines():
        sor = sor.strip()
        if not sor or sor.startswith("#") or "=" not in sor:
            continue
        kulcs, ertek = sor.split("=", 1)
        os.environ.setdefault(kulcs.strip(), ertek.strip().strip('"').strip("'"))


env_betoltes(MAPPA / ".env")

PORT = 8000
MODELL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELL}:generateContent"
OLDAL = (MAPPA / "index.html").read_bytes()


class AIHiba(Exception):
    """Az AI-hívás közben fellépő, a felhasználónak megjeleníthető hiba."""

    def __init__(self, uzenet: str, kod: int = 502):
        super().__init__(uzenet)
        self.kod = kod


def forditas(szoveg: str, cel_nyelv: str, stilus: str) -> str:
    """Elküldi a szöveget a Gemininek, és visszaadja a fordítást."""
    kulcs = os.environ.get("GEMINI_API_KEY", "").strip()
    if not kulcs:
        raise AIHiba("Nincs beállítva a GEMINI_API_KEY (írd be a .env fájlba).", 500)

    rendszer = (
        "Professzionális fordító vagy. A felhasználó szövegét fordítsd le a megadott "
        "célnyelvre a kért stílusban. Csak a fordítást add vissza, magyarázat, "
        "idézőjel vagy bevezető mondat nélkül. Őrizd meg a formázást és a sortöréseket."
    )
    keres = {
        "system_instruction": {"parts": [{"text": rendszer}]},
        "contents": [{
            "role": "user",
            "parts": [{"text": f"Célnyelv: {cel_nyelv}\nStílus: {stilus}\n\nSzöveg:\n{szoveg}"}],
        }],
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(keres).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": kulcs},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as v:
            valasz = json.load(v)
    except urllib.error.HTTPError as e:
        try:
            uzenet = json.load(e).get("error", {}).get("message", "")
        except (ValueError, AttributeError):
            uzenet = ""
        if e.code in (400, 401, 403) and "key" in uzenet.lower():
            raise AIHiba("Hibás API-kulcs (GEMINI_API_KEY a .env fájlban).", 500)
        if e.code == 429:
            raise AIHiba("Elérted az ingyenes keret korlátját, próbáld újra kicsit később.", 429)
        raise AIHiba(f"API-hiba ({e.code}): {uzenet or e.reason}")
    except (urllib.error.URLError, TimeoutError):
        raise AIHiba("Nem sikerült elérni az AI-szolgáltatást (nincs internet?).")

    try:
        reszek = valasz["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError):
        raise AIHiba("Az AI nem adott választ (lehet, hogy a tartalmat letiltotta).")
    return "".join(r.get("text", "") for r in reszek).strip()


class Kezelo(BaseHTTPRequestHandler):
    def _valasz(self, kod: int, tartalom: bytes, tipus: str) -> None:
        self.send_response(kod)
        self.send_header("Content-Type", tipus)
        self.send_header("Content-Length", str(len(tartalom)))
        self.end_headers()
        self.wfile.write(tartalom)

    def _json(self, kod: int, adat: dict) -> None:
        self._valasz(kod, json.dumps(adat, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._valasz(200, OLDAL, "text/html; charset=utf-8")
        else:
            self._json(404, {"hiba": "Nincs ilyen oldal."})

    def do_POST(self):
        if self.path != "/api/forditas":
            return self._json(404, {"hiba": "Nincs ilyen végpont."})
        try:
            hossz = int(self.headers.get("Content-Length", 0))
            adat = json.loads(self.rfile.read(hossz) or b"{}")
        except ValueError:
            return self._json(400, {"hiba": "Hibás kérés."})
        szoveg = str(adat.get("szoveg", "")).strip()
        if not szoveg:
            return self._json(400, {"hiba": "Adj meg fordítandó szöveget."})
        try:
            eredmeny = forditas(szoveg, str(adat.get("nyelv", "angol")), str(adat.get("stilus", "semleges")))
            self._json(200, {"forditas": eredmeny})
        except AIHiba as e:
            self._json(e.kod, {"hiba": str(e)})


if __name__ == "__main__":
    if not os.environ.get("GEMINI_API_KEY"):
        print("Figyelem: a GEMINI_API_KEY nincs beállítva (.env fájl), a fordítás nem fog működni.")
    print(f"AI fordító fut ({MODELL}): http://localhost:{PORT}  (leállítás: Ctrl+C)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Kezelo).serve_forever()
