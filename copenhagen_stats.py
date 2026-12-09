"""Automated demographic data fetching for Copenhagen Re-Commerce Matrix.

Downloads population by district and age from official Danish sources,
calculates the 18-35 share per district, and updates seed_data.py.

Sources (zero budget, no API key required):
  - Copenhagen Municipality Statistikbank (kk.statistikbank.dk), table KKBEF1
    "Population by marital status, age, sex, district and time".
    NOTE: kk.statistikbank.dk blocks automated POST requests from this host.
    Download the CSV manually from https://kk.statistikbank.dk/ and place it
    in data/input/kbbef1_total.csv (total population) and
    data/input/kbbef1_18_35.csv (ages 18-35). See README in data/input/.
  - Statistics Denmark StatBank API (api.statbank.dk), table FOLK1A
    for Frederiksberg (municipality code 147), which is a separate
    municipality and not present in KKBEF1. Fully automatic.

Usage:
    python copenhagen_stats.py           # dry-run: print fetched values
    python copenhagen_stats.py --apply   # update seed_data.py (verify first!)
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from pathlib import Path

import requests

DST_API_BASE = "https://api.statbank.dk/v1"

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


def _clean_number(raw: str) -> int:
    """Converte una stringa numerica danese in int."""
    if raw is None:
        return 0
    s = str(raw).strip().strip('"').replace(" ", "").replace(".", "").replace(",", ".")
    try:
        return int(float(s))
    except (ValueError, TypeError):
        return 0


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


def _parse_kkbef1_csv(path: Path) -> dict[str, dict[str, int]]:
    """Parsa un CSV KKBEF1 scaricato da kk.statistikbank.dk.

    Formato atteso (nessun header tradizionale):
        " "," "," "," ","2026Q4"
        "TOT Marital status total"
        " ","TOT Age total"
        " "," ","TOT Sex total"
        " "," "," ","1001 District - Indre By",58150

    L'età (es. "TOT Age total", "18 18 year") è in righe separate senza
    distretto e si applica alle righe distretto che seguono.
    """
    if not path.exists():
        return {}

    with open(path, encoding="latin-1") as f:
        content = f.read()

    for sep in [";", ","]:
        reader = csv.reader(io.StringIO(content), delimiter=sep)
        rows = list(reader)
        if not rows:
            continue

        data: dict[str, dict[str, int]] = {}
        current_age = ""

        for row in rows:
            # Trova se la riga contiene un codice distretto noto
            dist_code = None
            pop_raw = ""

            for i, field in enumerate(row):
                field = field.strip().strip('"')
                for code in COPENHAGEN_DISTRICT_CODES:
                    if field == code or field.startswith(code + " "):
                        dist_code = code
                        # La popolazione è l'ultimo campo della riga
                        pop_raw = row[-1].strip().strip('"')
                        break
                if dist_code:
                    break

            if dist_code is None:
                # Non è una riga distretto.
                # Se l'ultimo campo è un numero (popolazione), è una riga
                # "Copenhagen total" o simile: salta.
                last_field = row[-1].strip().strip('"') if row else ""
                last_clean = last_field.replace(" ", "").replace(".", "").replace(",", "")
                if last_clean.isdigit():
                    continue

                # Altrimenti cerca un campo età
                for field in row:
                    field = field.strip().strip('"')
                    if field and field not in (" ", ""):
                        fl = field.lower()
                        if any(k in fl for k in ["year", "age", "tot", "ialt", "total"]):
                            current_age = field
                            break
                continue

            # È una riga distretto
            pop = _clean_number(pop_raw)
            data.setdefault(dist_code, {"total": 0, "young_18_35": 0})

            # Classifica per età corrente
            if current_age.upper() == "TOT" or "total" in current_age.lower() or "ialt" in current_age.lower():
                data[dist_code]["total"] += pop
            else:
                age_num = _clean_number(current_age.split()[0]) if current_age.split() else -1
                if 18 <= age_num <= 35:
                    data[dist_code]["young_18_35"] += pop

        if data:
            return data

    return {}


def fetch_copenhagen_population() -> tuple[str, dict[str, dict[str, int]]]:
    total_data = _parse_kkbef1_csv(KKBEF1_TOTAL_CSV)
    young_data = _parse_kkbef1_csv(KKBEF1_YOUNG_CSV)

    if not total_data or not young_data:
        missing = []
        if not total_data:
            missing.append(str(KKBEF1_TOTAL_CSV))
        if not young_data:
            missing.append(str(KKBEF1_YOUNG_CSV))
        raise RuntimeError(
            "CSV KKBEF1 mancanti o non parsabili: " + ", ".join(missing)
        )

    merged: dict[str, dict[str, int]] = {}
    all_codes = set(total_data.keys()) | set(young_data.keys())
    for code in all_codes:
        merged[code] = {
            "total": total_data.get(code, {}).get("total", 0),
            "young_18_35": young_data.get(code, {}).get("young_18_35", 0),
        }
    return "manual_CSV", merged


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

    if not cph_data and not frb_data:
        print("[copenhagen_stats] Nessun dato scaricato. Esco.", file=sys.stderr)
        sys.exit(1)

    shares = calculate_shares(cph_data, frb_data)
    print("\n[copenhagen_stats] Share 18-35 calcolate:")
    for code in sorted(shares):
        name = DISTRICT_NAMES.get(code, FREDERIKSBERG_NAME if code == FREDERIKSBERG_CODE else code)
        print(f"  {name}: {shares[code]}%")

    if args.apply:
        seed_path = Path(__file__).resolve().parent / "seed_data.py"
        _update_seed(seed_path, shares)
        print(f"\n[copenhagen_stats] seed_data.py aggiornato ({seed_path}).")
    else:
        print("\n[copenhagen_stats] Dry-run completo. Usa --apply per aggiornare seed_data.py.")


if __name__ == "__main__":
    main()