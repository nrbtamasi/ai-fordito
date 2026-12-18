# AI fordító

Egyszerű webes program, amely a **Google Gemini** mesterséges intelligenciával fordít szöveget
a kiválasztott nyelvre és stílusban (hivatalos, baráti, tréfás…).

## Felépítés

| Fájl | Szerep |
|---|---|
| `szerver.py` | Python webszerver, csak beépített modulokkal; a `/api/forditas` végponton hívja a Gemini API-t |
| `index.html` | a felület: beviteli mező, nyelv- és stílusválasztó, eredmény |
| `.env` | **titkos** beállítások (az API-kulcs) – a szerver induláskor innen olvassa be; ne töltsd fel sehova |
| `.env.example` | minta a `.env`-hez, kulcs nélkül – ezt nyugodtan meg lehet osztani |
| `.gitignore` | megakadályozza, hogy a `.env` gitbe kerüljön |

Működés: böngésző → `POST /api/forditas` (JSON) → szerver → Gemini API → fordítás vissza a böngészőnek.
Az API-kulcs csak a szerveren van, a böngésző sosem látja.

## Ingyenes kulcs

1. Nyisd meg: <https://aistudio.google.com/apikey> és jelentkezz be Google-fiókkal.
2. **Create API key** → másold ki a kulcsot.

Az ingyenes keretnek napi/percenkénti korlátja van, de próbálgatásra bőven elég.

## Indítás

1. Ha még nincs `.env` fájl: másold le a `.env.example`-t `.env` néven, és írd be a kulcsodat:
   ```
   GEMINI_API_KEY=a-te-kulcsod
   ```
2. Indítsd a szervert:
   ```powershell
   python szerver.py
   ```
3. Böngészőben: <http://localhost:8000>  (fordítás: gomb vagy Ctrl+Enter)

Más modell használata (nem kötelező): a `.env`-be `GEMINI_MODEL=gemini-3.8-flash`.
Ha a terminálban `$env:GEMINI_API_KEY`-t állítasz be, az elsőbbséget élvez a `.env`-ben lévővel szemben.
