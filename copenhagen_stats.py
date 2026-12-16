"""Automated demographic data fetching for Copenhagen Re-Commerce Matrix.

Downloads population by district and age from official Danish sources,
calculates the 18-35 share per district, and updates seed_data.py.

Sources (zero budget, no API key required):
  - Copenhagen Municipality Statistikbank (kk.statistikbank.dk), table KKBEF1
    "Population by marital status, age, sex, district and time".
    Downloaded automatically via Playwright (Chromium headless) and saved to
    data/input/copenaghen_popolazione.csv. No manual CSV required.
  - Copenhagen Municipality Statistikbank (kk.statistikbank.dk), table KKIND3
    "Income for persons (14 years +) by district, unit, sex and type of income".
    Downloaded automatically via Playwright (Chromium headless) and saved to
    data/input/copenaghen_reddito.csv. No manual CSV required.
  - Statistics Denmark StatBank API (api.statbank.dk), table FOLK1A
    for Frederiksberg population (municipality code 147), which is a separate
    municipality and not present in KKBEF1. Fully automatic.
  - Statistics Denmark StatBank API (api.statbank.dk), table INDKP101
    for Frederiksberg average disposable income (DKK). Fully automatic.
    NOTE: table KKIND1 (municipal income by district) does not exist on
    kk.statistikbank.dk nor on api.statbank.dk.

Usage:
    python copenhagen_stats.py           # dry-run: print fetched values
    python copenhagen_stats.py --apply   # update seed_data.py (verify first!)
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import requests

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # playwright installato al volo da ensure_playwright()
    sync_playwright = None

try:
    from shapely.geometry import Point, shape
    from shapely.prepared import prep
except ImportError:  # shapely installato al volo da ensure_shapely()
    shape = None
    prep = None
    Point = None

DST_API_BASE = "https://api.statbank.dk/v1"
KKBEF1_URL = (
    "https://kk.statistikbank.dk/statbank5a/SelectVarVal/"
    "Define.asp?Maintable=KKBEF1&PLanguage=1"
)

COPENHAGEN_DISTRICT_CODES = [
    "1001",  # Indre By
    "1002",  # Østerbro
    "1003",  # Nørrebro
    "1004",  # Vesterbro/Kongens Enghave
    "1005",  # Valby
    "1006",  # Vanløse
    "1007",  # Brønshøj-Husum
    "1008",  # Bispebjerg
    "1009",  # Amager Øst
    "1010",  # Amager Vest
]

DISTRICT_NAMES = {
    "1001": "Indre By",
    "1002": "Østerbro",
    "1003": "Nørrebro",
    "1004": "Vesterbro / Kongens Enghave",
    "1005": "Valby",
    "1006": "Vanløse",
    "1007": "Brønshøj-Husum",
    "1008": "Bispebjerg",
    "1009": "Amager Øst",
    "1010": "Amager Vest",
}

FREDERIKSBERG_CODE = "147"
FREDERIKSBERG_NAME = "Frederiksberg"

AGE_YOUNG_CODES = [str(a) for a in range(18, 36)]

REQUEST_TIMEOUT = 30

INPUT_DIR = Path(__file__).resolve().parent / "data" / "input"
KKBEF1_TOTAL_CSV = INPUT_DIR / "kkbef1_total.csv"
KKBEF1_YOUNG_CSV = INPUT_DIR / "kkbef1_18_35.csv"
COPENHAGEN_POP_CSV = INPUT_DIR / "copenaghen_popolazione.csv"
KKIND3_URL = (
    "https://kk.statistikbank.dk/statbank5a/SelectVarVal/"
    "Define.asp?Maintable=KKIND3&PLanguage=1"
)
COPENHAGEN_INCOME_CSV = INPUT_DIR / "copenaghen_reddito.csv"

# --- WFS confini distretti (Comune di Copenaghen) ---
WFS_BYDEL_URL = (
    "https://wfs-kbhkort.kk.dk/k101/ows"
    "?service=WFS&version=1.0.0&request=GetFeature"
    "&typeName=k101:bydel&outputFormat=application/json"
    "&srsName=EPSG:4326"
)
COPENHAGEN_WFS_GEOJSON = INPUT_DIR / "copenaghen_bydel.geojson"

# --- Confine Frederiksberg Kommune (Overpass, EPSG:4326) ---
OSM_FRB_BOUNDARY_QUERY = """[out:json][timeout:25];
rel["name"="Frederiksberg Kommune"]["admin_level"="7"];
out body;
>;
out skel qt;
"""
FREDERIKSBERG_BOUNDARY_GEOJSON = INPUT_DIR / "frederiksberg_boundary.geojson"

# --- OpenStreetMap Overpass (negozi second-hand, raccolta tessili) ---
OSM_OVERPASS_URL = "https://overpass-api.de/api/interpreter"
OSM_QUERY = """[out:json][timeout:25];
area["name"="Københavns Kommune"]["admin_level"="7"]->.cph;
(
  nwr["shop"~"^(second_hand|charity)$"](area.cph);
  nwr["amenity"="recycling"]["recycling:clothes"="yes"](area.cph);
  nwr["amenity"="recycling"]["recycling:textiles"="yes"](area.cph);
);
out center;
"""
COPENHAGEN_OSM_JSON = INPUT_DIR / "osm_second_hand_textile.json"

# --- OpenStreetMap Overpass per Frederiksberg ---
OSM_FRB_QUERY = """[out:json][timeout:25];
area["name"="Frederiksberg Kommune"]["admin_level"="7"]->.frb;
(
  nwr["shop"~"^(second_hand|charity)$"](area.frb);
  nwr["amenity"="recycling"]["recycling:clothes"="yes"](area.frb);
  nwr["amenity"="recycling"]["recycling:textiles"="yes"](area.frb);
);
out center;
"""
FREDERIKSBERG_OSM_JSON = INPUT_DIR / "osm_frederiksberg_second_hand_textile.json"


def ensure_shapely() -> None:
    """Installa shapely se mancante."""
    global shape, prep, Point
    if shape is not None:
        return
    print("[copenhagen_stats] Installo shapely...")
    subprocess.run([sys.executable, "-m", "pip", "install", "shapely"], check=True)
    from shapely.geometry import Point as _Point, shape as _shape
    from shapely.prepared import prep as _prep
    shape = _shape
    prep = _prep
    Point = _Point


def _clean_number(raw: str) -> int:
    """Converte una stringa numerica danese in int."""
    if raw is None:
        return 0
    s = str(raw).strip().strip('"').replace(" ", "").replace(".", "").replace(",", ".")
    try:
        return int(float(s))
    except (ValueError, TypeError):
        return 0


def ensure_playwright() -> None:
    """Installa playwright e chromium se mancanti."""
    global sync_playwright
    if sync_playwright is None:
        print("[copenhagen_stats] Installo playwright...")
        subprocess.run([sys.executable, "-m", "pip", "install", "playwright"], check=True)
        from playwright.sync_api import sync_playwright as _sp

        sync_playwright = _sp
    try:
        with sync_playwright() as p:
            p.chromium.launch(headless=True).close()
    except Exception:
        print("[copenhagen_stats] Installo chromium...")
        subprocess.run(
            [sys.executable, "-m", "playwright", "install", "chromium"], check=True
        )


def download_kkbef1_csv() -> Path:
    """Scarica KKBEF1 da kk.statistikbank.dk via Playwright e salva in data/input/."""
    ensure_playwright()
    INPUT_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()

        print(f"[copenhagen_stats] Apro {KKBEF1_URL} ...")
        page.goto(KKBEF1_URL, timeout=60000)
        page.wait_for_load_state("networkidle")

        # --- Selezione grouping1 = "District" ---
        grouping1 = page.locator("select").nth(0)
        grouping1.select_option(value="202132316311319215491")  # "District"
        page.wait_for_timeout(1000)

        # var1 = distretti 1001-1010
        page.locator("select").nth(1).select_option(
            ["1001", "1002", "1003", "1004", "1005", "1006", "1007", "1008", "1009", "1010"]
        )
        # var2 = TOT (sesso)
        page.locator("select").nth(3).select_option(value="TOT")
        # var3 = TOT + età 18-35
        page.locator("select").nth(5).select_option(
            ["TOT"] + [f"{a:02d}" for a in range(18, 36)]
        )
        # var4 = TOT (stato civile)
        page.locator("select").nth(7).select_option(value="TOT")
        # var5 = primo trimestre (più recente)
        page.locator("select").nth(9).select_option(index=0)

        # Clicca Forward (SHOW TABLE)
        page.locator("input[name='Forward']").click()
        page.wait_for_load_state("networkidle")
        print("[copenhagen_stats] Tabella mostrata")

        # Pagina risultati: spunta Codes in sep. columns (name='dbl')
        try:
            page.locator("input[name='dbl']").check()
        except Exception:
            page.locator("input[type='checkbox']").first.check()
        print("[copenhagen_stats] Codes in sep. columns: spuntato")

        # Seleziona Semicolon sep. (*.csv) (name='fileformatid', value='6')
        page.locator("select[name='fileformatid']").select_option(value="6")
        print("[copenhagen_stats] Formato: Semicolon sep. (*.csv)")

        # Clicca submit1 e intercetta il download
        print("[copenhagen_stats] Avvio download CSV...")
        with page.expect_download(timeout=60000) as download_info:
            page.locator("input[name='submit1']").click()

        download = download_info.value
        download.save_as(str(COPENHAGEN_POP_CSV))
        print(f"[copenhagen_stats] CSV salvato in: {COPENHAGEN_POP_CSV}")
        browser.close()

    return COPENHAGEN_POP_CSV


def download_kkind3_csv() -> Path:
    """Scarica KKIND3 (reddito medio per distretto) da kk.statistikbank.dk via Playwright."""
    ensure_playwright()
    INPUT_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()

        print(f"[copenhagen_stats] Apro {KKIND3_URL} ...")
        page.goto(KKIND3_URL, timeout=60000)
        page.wait_for_load_state("networkidle")

        # --- Selezione grouping1 = "District" ---
        grouping1 = page.locator("select").nth(0)
        grouping1.select_option(value="202132316311319215491")  # "District"
        page.wait_for_timeout(1000)

        # var1 = distretti 1001-1010
        page.locator("select").nth(1).select_option(
            ["1001", "1002", "1003", "1004", "1005", "1006", "1007", "1008", "1009", "1010"]
        )
        page.wait_for_timeout(500)
        # var2 = UNIT: "003" = Average income for people with the type of income (DKK)
        page.locator("select").nth(3).select_option(value="003")
        page.wait_for_timeout(500)
        # var3 = kon: "TOT" = Sex total
        page.locator("select").nth(5).select_option(value="TOT")
        page.wait_for_timeout(500)
        # var4 = indkomsttype: "02" = Disposable income (select multiplo)
        page.locator("select").nth(7).select_option(value="02")
        page.wait_for_timeout(500)
        # var5 = time: prima opzione (anno più recente, dinamico)
        page.locator("select").nth(9).select_option(index=0)

        # Clicca Forward (SHOW TABLE)
        page.locator("input[name='Forward']").click()
        page.wait_for_load_state("networkidle")
        print("[copenhagen_stats] Tabella mostrata (KKIND3)")

        # Pagina risultati: spunta Codes in sep. columns (name='dbl')
        try:
            page.locator("input[name='dbl']").check()
        except Exception:
            page.locator("input[type='checkbox']").first.check()
        print("[copenhagen_stats] Codes in sep. columns: spuntato (KKIND3)")

        # Seleziona Semicolon sep. (*.csv) (name='fileformatid', value='6')
        page.locator("select[name='fileformatid']").select_option(value="6")
        print("[copenhagen_stats] Formato: Semicolon sep. (*.csv) (KKIND3)")

        # Clicca submit1 e intercetta il download
        print("[copenhagen_stats] Avvio download CSV reddito...")
        with page.expect_download(timeout=60000) as download_info:
            page.locator("input[name='submit1']").click()

        download = download_info.value
        download.save_as(str(COPENHAGEN_INCOME_CSV))
        print(f"[copenhagen_stats] CSV reddito salvato in: {COPENHAGEN_INCOME_CSV}")
        browser.close()

    return COPENHAGEN_INCOME_CSV


def fetch_frederiksberg_population() -> tuple[str, dict[str, dict[str, int]]]:
    """Scarica popolazione di Frederiksberg da FOLK1A (API nazionale)."""
    meta_resp = requests.get(
        f"{DST_API_BASE}/tableinfo/FOLK1A?format=JSON", timeout=REQUEST_TIMEOUT
    )
    meta_resp.raise_for_status()
    meta = meta_resp.json()

    time_var = next(
        (v for v in meta.get("variables", []) if v.get("id", "").upper() == "TID"),
        None,
    )
    if time_var is None:
        raise RuntimeError("Variabile TID non trovata in FOLK1A.")
    time_values = [v["id"] for v in time_var.get("values", [])]
    latest_quarter = sorted(time_values, reverse=True)[0]

    payload = {
        "table": "FOLK1A",
        "format": "CSV",
        "lang": "en",
        "variables": [
            {"code": "OMRÅDE", "values": [FREDERIKSBERG_CODE]},
            {"code": "KØN", "values": ["*"]},
            {"code": "ALDER", "values": ["*"]},
            {"code": "CIVILSTAND", "values": ["*"]},
            {"code": "Tid", "values": [latest_quarter]},
        ],
    }
    data_resp = requests.post(
        f"{DST_API_BASE}/data/FOLK1A", json=payload, timeout=REQUEST_TIMEOUT
    )
    data_resp.raise_for_status()

    reader = csv.reader(io.StringIO(data_resp.text), delimiter=";")
    all_rows = list(reader)
    if not all_rows:
        return latest_quarter, {}
    header = [c.strip().strip('"') for c in all_rows[0]]
    try:
        area_idx = header.index("OMRÅDE") if "OMRÅDE" in header else 0
        sex_idx = header.index("KØN") if "KØN" in header else 1
        age_idx = header.index("ALDER") if "ALDER" in header else 2
        civil_idx = header.index("CIVILSTAND") if "CIVILSTAND" in header else 3
        pop_idx = header.index("INDHOLD") if "INDHOLD" in header else len(header) - 1
    except ValueError:
        area_idx, sex_idx, age_idx, civil_idx, pop_idx = 0, 1, 2, 3, len(header) - 1
    total = 0
    young = 0
    for row in all_rows[1:]:
        if len(row) <= max(area_idx, sex_idx, age_idx, civil_idx, pop_idx):
            continue
        sex_raw = row[sex_idx].strip().strip('"')
        civil_raw = row[civil_idx].strip().strip('"')
        if sex_raw != "Total" or civil_raw != "Total":
            continue
        age_raw = row[age_idx].strip().strip('"')
        pop = _clean_number(row[pop_idx])
        if age_raw == "Age, total":
            total += pop
        else:
            age_num = _clean_number(age_raw.split()[0]) if age_raw.split() else -1
            if 18 <= age_num <= 35:
                young += pop
    return latest_quarter, {FREDERIKSBERG_CODE: {"total": total, "young_18_35": young}}


def fetch_frederiksberg_income() -> tuple[str, int | None]:
    """Scarica reddito medio disponibile pro capite di Frederiksberg da INDKP101 (API nazionale).

    Variabili selezionate:
      - OMRÅDE = 147 (Frederiksberg)
      - ENHED = 121 (Average income for people with the type of income (DKK))
      - KOEN = MOK (Sex total)
      - INDKOMSTTYPE = 100 (Disposable income)
      - Tid = "(1)" (ultimo periodo dinamico, senza anno fisso)
    """
    meta_resp = requests.get(
        f"{DST_API_BASE}/tableinfo/INDKP101?format=JSON&lang=en",
        timeout=REQUEST_TIMEOUT,
    )
    meta_resp.raise_for_status()
    meta = meta_resp.json()

    time_var = next(
        (v for v in meta.get("variables", []) if v.get("id", "").upper() == "TID"),
        None,
    )
    if time_var is None:
        raise RuntimeError("Variabile Tid non trovata in INDKP101.")
    time_values = [v["id"] for v in time_var.get("values", [])]
    latest_year = sorted(time_values, reverse=True)[0]

    payload = {
        "table": "INDKP101",
        "format": "CSV",
        "lang": "en",
        "variables": [
            {"code": "OMRÅDE", "values": [FREDERIKSBERG_CODE]},
            {"code": "ENHED", "values": ["121"]},
            {"code": "KOEN", "values": ["MOK"]},
            {"code": "INDKOMSTTYPE", "values": ["100"]},
            {"code": "Tid", "values": [latest_year]},
        ],
    }
    data_resp = requests.post(
        f"{DST_API_BASE}/data/INDKP101", json=payload, timeout=REQUEST_TIMEOUT
    )
    data_resp.raise_for_status()

    reader = csv.reader(io.StringIO(data_resp.text), delimiter=";")
    rows = list(reader)
    if len(rows) < 2:
        return "", None
    header = [c.strip().strip('"') for c in rows[0]]
    pop_idx = header.index("INDHOLD") if "INDHOLD" in header else len(header) - 1
    value = _clean_number(rows[1][pop_idx])
    return "", value if value > 0 else None


def download_wfs_bydel() -> Path:
    """Scarica confini distretti (bydele) da WFS del Comune di Copenaghen (EPSG:4326)."""
    ensure_shapely()
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[copenhagen_stats] Scarico WFS confini distretti da {WFS_BYDEL_URL} ...")
    r = requests.get(WFS_BYDEL_URL, timeout=60)
    r.raise_for_status()
    COPENHAGEN_WFS_GEOJSON.write_text(r.text, encoding="utf-8")
    print(f"[copenhagen_stats] WFS salvato in: {COPENHAGEN_WFS_GEOJSON}")
    return COPENHAGEN_WFS_GEOJSON


def download_osm_poi() -> Path:
    """Scarica POI OpenStreetMap (negozi second-hand/charity, raccolta tessili) via Overpass."""
    ensure_shapely()
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[copenhagen_stats] Scarico POI OpenStreetMap da {OSM_OVERPASS_URL} ...")
    r = overpass_get_with_retry({"data": OSM_QUERY})
    r.raise_for_status()
    COPENHAGEN_OSM_JSON.write_text(r.text, encoding="utf-8")
    print(f"[copenhagen_stats] OSM salvato in: {COPENHAGEN_OSM_JSON}")
    return COPENHAGEN_OSM_JSON


def overpass_get_with_retry(params: dict, max_retries: int = 3) -> requests.Response:
    """Esegue una GET su Overpass API con retry ed backoff esponenziale."""
    headers = {
        "User-Agent": "copenhagen-recommerce-matrix/1.0 (research)",
        "Accept": "application/json",
    }
    import time as _time
    for attempt in range(max_retries):
        try:
            r = requests.get(OSM_OVERPASS_URL, params=params, headers=headers, timeout=60)
            if r.status_code == 200:
                return r
            if r.status_code in (429, 502, 503, 504):
                wait = min(2 ** attempt, 30)
                print(f"[copenhagen_stats] Overpass {r.status_code}, attendo {wait}s (tentativo {attempt+1}/{max_retries})...")
                _time.sleep(wait)
                continue
            r.raise_for_status()
        except requests.exceptions.RequestException as exc:
            wait = min(2 ** attempt, 30)
            print(f"[copenhagen_stats] Errore Overpass: {exc}, attendo {wait}s (tentativo {attempt+1}/{max_retries})...")
            _time.sleep(wait)
    raise RuntimeError(f"Overpass API non disponibile dopo {max_retries} tentativi")


# Bounding box approssimativo di Frederiksberg Kommune (WGS84) come fallback
# quando Overpass non è disponibile. Coordinate derivate da OSM (relazione 2186660).
FREDERIKSBERG_BBOX_FALLBACK = [
    [12.5202, 55.6634],  # sud-ovest
    [12.5575, 55.6634],  # sud-est
    [12.5575, 55.6891],  # nord-est
    [12.5202, 55.6891],  # nord-ovest
    [12.5202, 55.6634],  # chiusura poligono
]


def download_frederiksberg_boundary() -> Path:
    """Scarica il confine di Frederiksberg Kommune da Overpass e salva come GeoJSON.

    Se Overpass non è disponibile, usa un bounding box approssimativo come fallback.
    """
    ensure_shapely()
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    print("[copenhagen_stats] Scarico confine Frederiksberg da Overpass ...")
    try:
        r = overpass_get_with_retry({"data": OSM_FRB_BOUNDARY_QUERY})
        r.raise_for_status()
        data = r.json()
        elements = data.get("elements", [])
        relation = None
        ways = {}
        nodes = {}
        for el in elements:
            if el.get("type") == "relation":
                relation = el
            elif el.get("type") == "way":
                ways[el["id"]] = el.get("nodes", [])
            elif el.get("type") == "node":
                nodes[el["id"]] = {"lat": el.get("lat"), "lon": el.get("lon")}
        if relation is None or not ways:
            raise RuntimeError("Impossibile trovare il confine di Frederiksberg nella risposta Overpass.")
        way_ids = [m["ref"] for m in relation.get("members", []) if m.get("type") == "way"]
        if not way_ids:
            raise RuntimeError("Nessun way trovato nella relazione di Frederiksberg.")
        way_node_ids = ways.get(way_ids[0], [])
        coords = []
        for nid in way_node_ids:
            n = nodes.get(nid)
            if n:
                coords.append([n["lon"], n["lat"]])
        if len(coords) < 4:
            raise RuntimeError(f"Coordinate insufficienti per il confine di Frederiksberg: {len(coords)}")
        print(f"[copenhagen_stats] Confine Frederiksberg ottenuto da Overpass ({len(coords)} punti).")
    except Exception as exc:
        print(f"[copenhagen_stats] Overpass non disponibile ({exc}), uso bounding box approssimativo come fallback.")
        coords = FREDERIKSBERG_BBOX_FALLBACK
    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "name": "Frederiksberg",
                    "kommune_kode": "0147",
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [coords],
                },
            }
        ],
    }
    FREDERIKSBERG_BOUNDARY_GEOJSON.write_text(json.dumps(geojson, ensure_ascii=False), encoding="utf-8")
    print(f"[copenhagen_stats] Confine Frederiksberg salvato in: {FREDERIKSBERG_BOUNDARY_GEOJSON}")
    return FREDERIKSBERG_BOUNDARY_GEOJSON


def download_osm_poi_frederiksberg() -> Path:
    """Scarica POI OpenStreetMap per Frederiksberg (negozi second-hand/charity, raccolta tessili)."""
    ensure_shapely()
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[copenhagen_stats] Scarico POI OpenStreetMap Frederiksberg da {OSM_OVERPASS_URL} ...")
    r = overpass_get_with_retry({"data": OSM_FRB_QUERY})
    r.raise_for_status()
    FREDERIKSBERG_OSM_JSON.write_text(r.text, encoding="utf-8")
    print(f"[copenhagen_stats] OSM Frederiksberg salvato in: {FREDERIKSBERG_OSM_JSON}")
    return FREDERIKSBERG_OSM_JSON


def load_frederiksberg_polygon() -> dict:
    """Carica il poligono di Frederiksberg dal GeoJSON."""
    if not FREDERIKSBERG_BOUNDARY_GEOJSON.exists():
        download_frederiksberg_boundary()
    gj = json.loads(FREDERIKSBERG_BOUNDARY_GEOJSON.read_text(encoding="utf-8"))
    feat = gj["features"][0]
    geom = shape(feat["geometry"])
    return {
        "name": feat["properties"]["name"],
        "geometry": geom,
        "prepared": prep(geom),
    }


def load_osm_points_frederiksberg() -> list[dict]:
    """Carica punti OSM per Frederiksberg e restituisce lista di {lat, lon, tipo}."""
    if not FREDERIKSBERG_OSM_JSON.exists():
        download_osm_poi_frederiksberg()
    data = json.loads(FREDERIKSBERG_OSM_JSON.read_text(encoding="utf-8"))
    points: list[dict] = []
    for el in data.get("elements", []):
        tags = el.get("tags", {})
        shop = tags.get("shop")
        if shop in ("second_hand", "charity"):
            tipo = "negozi_second_hand"
        elif tags.get("amenity") == "recycling" and tags.get("recycling:clothes") == "yes":
            tipo = "raccolta_tessili"
        elif tags.get("amenity") == "recycling" and tags.get("recycling:textiles") == "yes":
            tipo = "raccolta_tessili"
        else:
            continue
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        if lat is None or lon is None:
            continue
        points.append({"lat": float(lat), "lon": float(lon), "tipo": tipo})
    return points


def load_district_polygons() -> dict[str, dict]:
    """Carica poligoni distretti da WFS GeoJSON.

    Restituisce dict codice_bydel_nr -> {name, geometry, prepared}.
    """
    if not COPENHAGEN_WFS_GEOJSON.exists():
        download_wfs_bydel()
    gj = json.loads(COPENHAGEN_WFS_GEOJSON.read_text(encoding="utf-8"))
    districts: dict[str, dict] = {}
    for feat in gj["features"]:
        props = feat["properties"]
        bydel_nr = str(props["bydel_nr"])
        navn = props["navn"]
        geom = shape(feat["geometry"])
        districts[bydel_nr] = {
            "name": navn,
            "geometry": geom,
            "prepared": prep(geom),
        }
    return districts


def load_osm_points() -> list[dict]:
    """Carica punti OSM e restituisce lista di {lat, lon, tipo}.

    Tipo: "negozio_second_hand" o "raccolta_tessili".
    """
    if not COPENHAGEN_OSM_JSON.exists():
        download_osm_poi()
    data = json.loads(COPENHAGEN_OSM_JSON.read_text(encoding="utf-8"))
    points: list[dict] = []
    for el in data.get("elements", []):
        tags = el.get("tags", {})
        shop = tags.get("shop")
        if shop in ("second_hand", "charity"):
            tipo = "negozi_second_hand"
        elif tags.get("amenity") == "recycling" and tags.get("recycling:clothes") == "yes":
            tipo = "raccolta_tessili"
        elif tags.get("amenity") == "recycling" and tags.get("recycling:textiles") == "yes":
            tipo = "raccolta_tessili"
        else:
            continue
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        if lat is None or lon is None:
            continue
        points.append({"lat": float(lat), "lon": float(lon), "tipo": tipo})
    return points


def _wfs_name_to_seed_name(navn: str) -> str:
    """Mappa nome danese WFS -> nome usato in seed_data.py."""
    mapping = {
        "Indre By": "Indre By",
        "Østerbro": "Østerbro",
        "Nørrebro": "Nørrebro",
        "Vesterbro-Kongens Enghave": "Vesterbro / Kongens Enghave",
        "Valby": "Valby",
        "Vanløse": "Vanløse",
        "Brønshøj-Husum": "Brønshøj-Husum",
        "Bispebjerg": "Bispebjerg",
        "Amager Øst": "Amager Øst",
        "Amager Vest": "Amager Vest",
    }
    return mapping.get(navn, navn)


def assign_points_to_districts(
    districts: dict[str, dict],
    points: list[dict],
) -> dict[str, dict[str, int]]:
    """Assegna ogni punto OSM al distretto contenente e conta per tipo."""
    counts: dict[str, dict[str, int]] = {
        code: {"negozi_second_hand": 0, "raccolta_tessili": 0} for code in districts
    }
    for pt in points:
        p = Point(pt["lon"], pt["lat"])
        for code, dist in districts.items():
            if dist["prepared"].contains(p):
                counts[code][pt["tipo"]] += 1
                break
    return counts


def calculate_supply_gap_scores(
    counts: dict[str, dict[str, int]],
    populations: dict[str, int],
) -> tuple[dict[str, float], dict[str, float]]:
    """Calcola waste_supply_score e market_gap_score normalizzati 0-10.

    - waste_supply_score: punti raccolta tessili per 1000 abitanti (più = più alto).
    - market_gap_score: negozi second_hand per 1000 abitanti (meno = più gap = più alto).
    """
    supply_rates: dict[str, float] = {}
    gap_rates: dict[str, float] = {}
    for code in counts:
        pop = populations.get(code, 1)
        tessili = counts[code]["raccolta_tessili"]
        negozi = counts[code]["negozi_second_hand"]
        supply_rates[code] = (tessili / pop * 1000) if pop > 0 else 0.0
        gap_rates[code] = (negozi / pop * 1000) if pop > 0 else 0.0

    def _normalize_direct(rates: dict[str, float]) -> dict[str, float]:
        vals = list(rates.values())
        vmin, vmax = min(vals), max(vals)
        if vmax == vmin:
            return {k: 5.0 for k in rates}
        return {k: round((v - vmin) / (vmax - vmin) * 10.0, 2) for k, v in rates.items()}

    def _normalize_inverse(rates: dict[str, float]) -> dict[str, float]:
        vals = list(rates.values())
        vmin, vmax = min(vals), max(vals)
        if vmax == vmin:
            return {k: 5.0 for k in rates}
        return {k: round((vmax - v) / (vmax - vmin) * 10.0, 2) for k, v in rates.items()}

    waste_scores = _normalize_direct(supply_rates)
    gap_scores = _normalize_inverse(gap_rates)
    return waste_scores, gap_scores


def _update_seed_scores(
    path: Path,
    waste_scores: dict[str, float],
    gap_scores: dict[str, float],
    frb_waste: float | None = None,
    frb_gap: float | None = None,
) -> None:
    """Aggiorna waste_supply_score e market_gap_score in seed_data.py."""
    districts = load_district_polygons()
    text = path.read_text(encoding="utf-8")
    for code, score in waste_scores.items():
        name = _wfs_name_to_seed_name(districts[code]["name"]) if code in districts else DISTRICT_NAMES.get(code, code)
        pattern = re.compile(
            fr'(\"name\": \"{re.escape(name)}\".*?\"waste_supply_score\": )(\d+\.?\d*)',
            re.DOTALL,
        )
        text, n = pattern.subn(lambda m: m.group(1) + str(score), text, count=1)
        if n == 0:
            print(
                f"[copenhagen_stats] AVVISO: distretto '{name}' non trovato per waste_supply_score",
                file=sys.stderr,
            )
    for code, score in gap_scores.items():
        name = _wfs_name_to_seed_name(districts[code]["name"]) if code in districts else DISTRICT_NAMES.get(code, code)
        pattern = re.compile(
            fr'(\"name\": \"{re.escape(name)}\".*?\"market_gap_score\": )(\d+\.?\d*)',
            re.DOTALL,
        )
        text, n = pattern.subn(lambda m: m.group(1) + str(score), text, count=1)
        if n == 0:
            print(
                f"[copenhagen_stats] AVVISO: distretto '{name}' non trovato per market_gap_score",
                file=sys.stderr,
            )
    # Frederiksberg: punteggi passati direttamente (non ha poligono WFS)
    if frb_waste is not None:
        pattern = re.compile(
            fr'(\"name\": \"{re.escape(FREDERIKSBERG_NAME)}\".*?\"waste_supply_score\": )(\\\d+\\.?\\d*)',
            re.DOTALL,
        )
        text, n = pattern.subn(lambda m: m.group(1) + str(frb_waste), text, count=1)
        if n == 0:
            print(
                f"[copenhagen_stats] AVVISO: distretto '{FREDERIKSBERG_NAME}' non trovato per waste_supply_score",
                file=sys.stderr,
            )
    if frb_gap is not None:
        pattern = re.compile(
            fr'(\"name\": \"{re.escape(FREDERIKSBERG_NAME)}\".*?\"market_gap_score\": )(\\\d+\\.?\\d*)',
            re.DOTALL,
        )
        text, n = pattern.subn(lambda m: m.group(1) + str(frb_gap), text, count=1)
        if n == 0:
            print(
                f"[copenhagen_stats] AVVISO: distretto '{FREDERIKSBERG_NAME}' non trovato per market_gap_score",
                file=sys.stderr,
            )
    path.write_text(text, encoding="utf-8")


def _update_seed_income(path: Path, incomes: dict[str, int | None]) -> None:
    """Aggiorna avg_income_dkk in seed_data.py per i distretti specificati."""
    text = path.read_text(encoding="utf-8")
    for code, income in incomes.items():
        if income is None:
            continue
        name = DISTRICT_NAMES.get(code, FREDERIKSBERG_NAME if code == FREDERIKSBERG_CODE else code)
        pattern = re.compile(
            rf'(\"name\": \"{re.escape(name)}\".*?\"avg_income_dkk\": )(\d+)',
            re.DOTALL,
        )
        text, n = pattern.subn(lambda m: m.group(1) + str(income), text, count=1)
        if n == 0:
            print(
                f"[copenhagen_stats] AVVISO: distretto '{name}' non trovato in seed_data.py per avg_income_dkk",
                file=sys.stderr,
            )
    path.write_text(text, encoding="utf-8")


def _parse_copenaghen_popolazione_csv(path: Path) -> tuple[str, dict[str, dict[str, int]]]:
    """Parsa il CSV KKBEF1 scaricato da kk.statistikbank.dk via Playwright.

    Formato del file (separatore `;`, codifica cp1252/latin-1):
        Riga 0: titolo
        Riga 1: vuota
        Riga 2: " "," "," "," ","District - Indre By";... (nomi distretti)
        Riga 3: "Marital status total"
        Riga 4: " ","Sex total"
        Riga 5: " "," ","2026Q4"                              <- trimestre (campo 2)
        Riga 6: " "," "," ","Age total";58150;82393;...       <- totale per distretto (campi 5-14)
        Riga 7: " "," "," ","18 year";569;744;...             <- età 18
        ...
        Riga 21: " "," "," ","35 year";805;1371;...            <- età 35

    Le colonne 5-14 corrispondono rispettivamente a COPENHAGEN_DISTRICT_CODES
    (1001 Indre By ... 1010 Amager Vest).
    """
    if not path.exists():
        raise FileNotFoundError(f"CSV non trovato: {path}")

    with open(path, encoding="cp1252", errors="replace") as f:
        content = f.read()

    reader = csv.reader(io.StringIO(content), delimiter=";")
    rows = [r for r in reader if r]

    if len(rows) < 7:
        raise RuntimeError(f"CSV KKBEF1 troppo corto ({len(rows)} righe): {path}")

    # Estrai il trimestre dalla riga 6 (index 5, campo 2)
    quarter = ""
    if len(rows[5]) > 2:
        q_raw = rows[5][2].strip().strip('"')
        m = re.search(r"\d{4}Q[1-4]", q_raw)
        if m:
            quarter = m.group(0)

    # Inizializza dati per ogni distretto (colonne 5-14)
    data: dict[str, dict[str, int]] = {}
    for idx, code in enumerate(COPENHAGEN_DISTRICT_CODES):
        data[code] = {"total": 0, "young_18_35": 0}

    for row in rows:
        if len(row) < 5:
            continue
        # Il campo etichetta è solitamente il campo 3 (dopo 3 campi vuoti " ")
        label = row[3].strip().strip('"') if len(row) > 3 else ""

        # Valori per distretto: campi 4..13 (dopo i 4 campi vuoti/etichetta)
        values = []
        for col in range(4, 14):
            if col < len(row):
                values.append(_clean_number(row[col]))
            else:
                values.append(0)

        if label == "Age total":
            for i, code in enumerate(COPENHAGEN_DISTRICT_CODES):
                data[code]["total"] += values[i]
        else:
            # Età singola: verifica se è nel range 18-35
            m = re.match(r"^(\d+)\s*year", label, re.IGNORECASE)
            if m:
                age_num = int(m.group(1))
                if 18 <= age_num <= 35:
                    for i, code in enumerate(COPENHAGEN_DISTRICT_CODES):
                        data[code]["young_18_35"] += values[i]

    return quarter, data


def _parse_kkind3_csv(path: Path) -> tuple[str, dict[str, int]]:
    """Parsa il CSV KKIND3 scaricato da kk.statistikbank.dk via Playwright.

    Formato del file (separatore `;`, codifica cp1252/latin-1):
        Riga 0: titolo
        Riga 1: vuota
        Riga 2: " "," "," "," ","District - Indre By";... (nomi distretti)
        Riga 3: "Disposable income"
        Riga 4: " ","Sex total"
        Riga 5: " "," ","Average income for people with the type of income (DKK)"
        Riga 6: " "," "," ","2025";413483;353590;264400;... (anno + valori distretto)

    L'anno è al campo 3, i valori per distretto ai campi 4-13
    (respectivamente COPENHAGEN_DISTRICT_CODES 1001-1010).
    """
    if not path.exists():
        raise FileNotFoundError(f"CSV reddito non trovato: {path}")

    with open(path, encoding="cp1252", errors="replace") as f:
        content_inner = f.read()

    reader = csv.reader(io.StringIO(content_inner), delimiter=";")
    rows = [r for r in reader if r]

    if len(rows) < 7:
        raise RuntimeError(f"CSV KKIND3 troppo corto ({len(rows)} righe): {path}")

    # Trova la riga dati: contiene un anno (YYYY) al campo 3 e almeno 14 campi
    year = ""
    data_row = None
    for row in rows:
        if len(row) >= 14:
            m = re.search(r"\d{4}", row[3].strip().strip('"') if len(row) > 3 else "")
            if m:
                year = m.group(0)
                data_row = row
                break

    if data_row is None:
        raise RuntimeError(f"Nessuna riga dati trovata in CSV KKIND3: {path}")

    # Estrai i valori per distretto (campi 4-13)
    data: dict[str, int] = {}
    for i, code in enumerate(COPENHAGEN_DISTRICT_CODES):
        col = 4 + i
        if col < len(data_row):
            data[code] = _clean_number(data_row[col])
        else:
            data[code] = 0

    return year, data


def fetch_copenhagen_population() -> tuple[str, dict[str, dict[str, int]]]:
    """Scarica (se necessario) e parsa KKBEF1 per Copenaghen.

    Se data/input/copenaghen_popolazione.csv non esiste, lo scarica
    automaticamente da kk.statistikbank.dk tramite Playwright.
    """
    if not COPENHAGEN_POP_CSV.exists():
        print(f"[copenhagen_stats] CSV mancante, scarico da {KKBEF1_URL} ...")
        download_kkbef1_csv()

    quarter, data = _parse_copenaghen_popolazione_csv(COPENHAGEN_POP_CSV)

    if not data:
        raise RuntimeError(
            f"CSV KKBEF1 non parsabile: {COPENHAGEN_POP_CSV}"
        )
    return quarter, data


def calculate_shares(
    cph_data: dict[str, dict[str, int]],
    frb_data: dict[str, dict[str, int]],
) -> dict[str, float | None]:
    shares: dict[str, float | None] = {}
    all_codes = set(cph_data.keys()) | set(frb_data.keys())
    for code in sorted(all_codes):
        entry = cph_data.get(code) or frb_data.get(code) or {}
        total = entry.get("total", 0)
        young = entry.get("young_18_35", 0)
        if total > 0:
            shares[code] = round(young / total * 100, 2)
        else:
            shares[code] = None
    return shares


def _update_seed(path: Path, shares: dict[str, float | None]) -> None:
    text = path.read_text(encoding="utf-8")
    for code, share in shares.items():
        if share is None:
            continue
        name = DISTRICT_NAMES.get(code, FREDERIKSBERG_NAME if code == FREDERIKSBERG_CODE else code)
        pattern = re.compile(
            rf'("name": "{re.escape(name)}".*?"population_gen_z": )(\d+\.?\d*)',
            re.DOTALL,
        )
        text, n = pattern.subn(lambda m: m.group(1) + str(share), text, count=1)
        if n == 0:
            print(
                f"[copenhagen_stats] AVVISO: distretto '{name}' non trovato in seed_data.py",
                file=sys.stderr,
            )
    path.write_text(text, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Scarica dati demografici reali per i distretti di Copenhagen e aggiorna seed_data.py."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Aggiorna seed_data.py con i valori scaricati (esegui solo dopo aver verificato i numeri).",
    )
    args = parser.parse_args()

    cph_data = {}
    frb_data = {}

    print("[copenhagen_stats] Lettura CSV KKBEF1 (Copenaghen)...")
    try:
        cph_quarter, cph_data = fetch_copenhagen_population()
        print(f"[copenhagen_stats] Fonte Copenaghen: {cph_quarter}")
        for code in sorted(cph_data):
            entry = cph_data[code]
            name = DISTRICT_NAMES.get(code, code)
            share = (entry["young_18_35"] / entry["total"] * 100) if entry["total"] else 0
            print(f"  {name} ({code}): totale={entry['total']:,}, 18-35={entry['young_18_35']:,}, share={share:.2f}%")
    except Exception as exc:
        print(f"[copenhagen_stats] ERRORE KKBEF1 CSV: {exc}", file=sys.stderr)
        cph_data = {}

    print("[copenhagen_stats] Scaricamento popolazione da FOLK1A (Frederiksberg)...")
    try:
        frb_quarter, frb_data = fetch_frederiksberg_population()
        print(f"[copenhagen_stats] Trimestre Frederiksberg: {frb_quarter}")
        for code in sorted(frb_data):
            entry = frb_data[code]
            share = (entry["young_18_35"] / entry["total"] * 100) if entry["total"] else 0
            print(f"  Frederiksberg ({code}): totale={entry['total']:,}, 18-35={entry['young_18_35']:,}, share={share:.2f}%")
    except Exception as exc:
        print(f"[copenhagen_stats] ERRORE FOLK1A: {exc}", file=sys.stderr)
        frb_data = {}

    frb_income = None
    frb_income_year = ""
    print("[copenhagen_stats] Scaricamento reddito da INDKP101 (Frederiksberg)...")
    try:
        frb_income_year, frb_income = fetch_frederiksberg_income()
        print(
            f"[copenhagen_stats] Anno reddito Frederiksberg: {frb_income_year}, valore: {frb_income} DKK"
        )
    except Exception as exc:
        print(f"[copenhagen_stats] ERRORE INDKP101: {exc}", file=sys.stderr)

    cph_income: dict[str, int] = {}
    cph_income_year = ""
    print("[copenhagen_stats] Scaricamento reddito KKIND3 (10 bydele Copenaghen)...")
    try:
        if not COPENHAGEN_INCOME_CSV.exists():
            print(f"[copenhagen_stats] CSV reddito mancante, scarico da {KKIND3_URL} ...")
            download_kkind3_csv()
        cph_income_year, cph_income = _parse_kkind3_csv(COPENHAGEN_INCOME_CSV)
        print(f"[copenhagen_stats] Fonte reddito Copenaghen: {cph_income_year}")
        for code in sorted(cph_income):
            name = DISTRICT_NAMES.get(code, code)
            print(f"  {name} ({code}): avg_income_dkk={cph_income[code]:,} DKK")
    except Exception as exc:
        print(f"[copenhagen_stats] ERRORE KKIND3 CSV: {exc}", file=sys.stderr)
        cph_income = {}

    if not cph_data and not frb_data and frb_income is None and not cph_income:
        print("[copenhagen_stats] Nessun dato scaricato. Esco.", file=sys.stderr)
        sys.exit(1)

    # --- waste_supply_score e market_gap_score da WFS + OpenStreetMap ---
    waste_scores: dict[str, float] = {}
    gap_scores: dict[str, float] = {}
    print("\n[copenhagen_stats] Calcolo waste_supply_score e market_gap_score (WFS + OSM)...")
    try:
        districts = load_district_polygons()
        points = load_osm_points()
        counts = assign_points_to_districts(districts, points)
        # Popolazioni totali per i 10 bydele (da cph_data).
        # I codici WFS bydel_nr (1-10) mappano ai codici distretto (1001-1010) via +1000.
        pop_totals = {}
        for wfs_code in districts:
            district_code = str(int(wfs_code) + 1000)
            pop_totals[wfs_code] = cph_data.get(district_code, {}).get("total", 0)
        waste_scores, gap_scores = calculate_supply_gap_scores(counts, pop_totals)
        for code in sorted(waste_scores):
            name = _wfs_name_to_seed_name(districts[code]["name"])
            print(
                f"  {name} ({code}): negozi={counts[code]['negozi_second_hand']}, "
                f"tessili={counts[code]['raccolta_tessili']}, "
                f"waste={waste_scores[code]}, gap={gap_scores[code]}"
            )
    except Exception as exc:
        print(f"[copenhagen_stats] ERRORE WFS/OSM score: {exc}", file=sys.stderr)

    # --- waste_supply_score e market_gap_score per Frederiksberg (Overpass) ---
    frb_waste_score: float | None = None
    frb_gap_score: float | None = None
    print("\n[copenhagen_stats] Calcolo waste_supply_score e market_gap_score per Frederiksberg (OSM)...")
    try:
        frb_polygon = load_frederiksberg_polygon()
        frb_points = load_osm_points_frederiksberg()
        frb_counts = {"negozi_second_hand": 0, "raccolta_tessili": 0}
        for pt in frb_points:
            p = Point(pt["lon"], pt["lat"])
            if frb_polygon["prepared"].contains(p):
                frb_counts[pt["tipo"]] += 1
        # Popolazione Frederiksberg da frb_data
        frb_pop = frb_data.get(FREDERIKSBERG_CODE, {}).get("total", 1)
        frb_waste_rate = (frb_counts["raccolta_tessili"] / frb_pop * 1000) if frb_pop > 0 else 0.0
        frb_gap_rate = (frb_counts["negozi_second_hand"] / frb_pop * 1000) if frb_pop > 0 else 0.0
        # Normalizzazione rispetto ai 10 bydele (min-max)
        all_waste = list(waste_scores.values()) + [frb_waste_rate]
        all_gap = list(gap_scores.values()) + [frb_gap_rate]
        wmin, wmax = min(all_waste), max(all_waste)
        gmin, gmax = min(all_gap), max(all_gap)
        if wmax == wmin:
            frb_waste_score = 5.0
        else:
            frb_waste_score = round((frb_waste_rate - wmin) / (wmax - wmin) * 10.0, 2)
        if gmax == gmin:
            frb_gap_score = 5.0
        else:
            frb_gap_score = round((gmax - frb_gap_rate) / (gmax - gmin) * 10.0, 2)
        print(
            f"  Frederiksberg ({FREDERIKSBERG_CODE}): negozi={frb_counts['negozi_second_hand']}, "
            f"tessili={frb_counts['raccolta_tessili']}, "
            f"waste={frb_waste_score}, gap={frb_gap_score}"
        )
    except Exception as exc:
        print(f"[copenhagen_stats] ERRORE Frederiksberg score: {exc}", file=sys.stderr)

    shares = calculate_shares(cph_data, frb_data)
    print("\n[copenhagen_stats] Share 18-35 calcolate:")
    for code in sorted(shares):
        name = DISTRICT_NAMES.get(code, FREDERIKSBERG_NAME if code == FREDERIKSBERG_CODE else code)
        print(f"  {name}: {shares[code]}%")

    print("\n[copenhagen_stats] Reddito medio per distretto calcolato:")
    all_incomes: dict[str, int | None] = {}
    for code in COPENHAGEN_DISTRICT_CODES:
        all_incomes[code] = cph_income.get(code)
        name = DISTRICT_NAMES.get(code, code)
        print(f"  {name} ({code}): {all_incomes[code]} DKK")
    all_incomes[FREDERIKSBERG_CODE] = frb_income
    print(f"  Frederiksberg ({FREDERIKSBERG_CODE}): {frb_income} DKK")

    seed_path = Path(__file__).resolve().parent / "seed_data.py"
    if args.apply:
        _update_seed(seed_path, shares)
        _update_seed_income(seed_path, all_incomes)
        print(f"\n[copenhagen_stats] seed_data.py aggiornato ({seed_path}).")
    else:
        print("\n[copenhagen_stats] Dry-run completo. Usa --apply per aggiornare seed_data.py.")
        _update_seed_scores(seed_path, waste_scores, gap_scores, frb_waste_score, frb_gap_score)


if __name__ == "__main__":
    main()