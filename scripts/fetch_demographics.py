"""Fetch real demographic data from Danish Statistics (StatBank) API.

Downloads population by district and age group for Copenhagen municipality,
calculates the 18-35 share, and prints values ready to paste into seed_data.py.

Zero-budget: uses only the Python standard library + requests (already a project
dependency). No API key required for StatBank.

WARNING: The StatBank table IDs below are placeholders that MUST be verified
against api.statbank.dk before running. Do not commit real numbers here — they
must come from a live API call.

Usage:
    python scripts/fetch_demographics.py           # dry-run: print fetched values
    python scripts/fetch_demographics.py --apply   # update seed_data.py (verify first!)
"""

import argparse
import json
import re
import sys
from typing import Any
from pathlib import Path

import requests

STATBANK_BASE = "https://api.statbank.dk/v1"
SEED_PATH = Path(__file__).resolve().parents[1] / "seed_data.py"

# ---------------------------------------------------------------------------
# CONFIGURA QUI I CODICI TABELLA DOPO AVERLI VERIFICATI SU api.statbank.dk
# ---------------------------------------------------------------------------
# Esempio di tabella candidata (da verificare): popolazione per età e comune.
TABLE_POPULATION = ""  # es. "FOLK1A" o simile — da cercare su StatBank

# Codice della variabile "area/comune" nella tabella (da verificare)
VAR_AREA = "OMRÅDE"

# Codice della variabile "tempo/anno" nella tabella (da verificare)
VAR_TIME = "TID"

# Codice della variabile "età" nella tabella (da verificare)
VAR_AGE = "ALDER"

# Anno di riferimento più recente disponibile
REFERENCE_YEAR = "2024"

# Distretti di Copenhagen (kommunekoder o nomi usati nella tabella StatBank)
COPENHAGEN_DISTRICTS = [
    "Indre By",
    "Østerbro",
    "Nørrebro",
    "Vesterbro/Kongens Enghave",
    "Valby",
    "Vanløse",
    "Brønshøj-Husum",
    "Bispebjerg",
    "Amager Øst",
    "Amager Vest",
    "Frederiksberg",
]


def fetch_statbank_data(table_id: str, variables: list[dict[str, Any]]) -> dict[str, Any]:
    """Chiama l'endpoint DATA della StatBank API e restituisce il JSON parsato."""
    if not table_id:
        raise ValueError("TABLE_POPULATION non configurato: imposta il codice tabella su api.statbank.dk")

    url = f"{STATBANK_BASE}/data/{table_id}"
    payload = {"variables": variables}
    headers = {"Content-Type": "application/json; charset=utf-8"}

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        response.raise_for_status()
    except requests.RequestException as exc:
        print(f"[fetch_demographics] Errore chiamata StatBank API: {exc}", file=sys.stderr)
        raise

    return response.json()


def list_available_tables(limit: int = 50) -> None:
    """Elenca le tabelle StatBank disponibili (per scoprire il codice corretto)."""
    url = f"{STATBANK_BASE}/tables"
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
    except requests.RequestException as exc:
        print(f"[fetch_demographics] Impossibile elencare tabelle: {exc}", file=sys.stderr)
        return

    data = response.json()
    print(f"[fetch_demographics] Tabelle trovate: {len(data)} (mostrando prime {limit})")
    for item in data[:limit]:
        # La struttura dipende dalla risposta API; stampa grezzo per ispezione
        print(json.dumps(item, ensure_ascii=False)[:200])


def _extract_values(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Estrae le righe dati dalla risposta StatBank in formato dizionario."""
    rows = []
    raw = data.get("data", data if isinstance(data, list) else [])
    for row in raw:
        if isinstance(row, dict):
            rows.append(row)
    return rows


def compute_gen_z_share(rows: list[dict[str, Any]]) -> dict[str, float | None]:
    """Calcola la share 18-35 per distretto dalle righe StatBank.

    Restituisce un dict {nome_distretto: share_0_1} oppure None se i dati
    non sono disponibili per quel distretto.
    """
    shares: dict[str, float | None] = {}
    for row in rows:
        area = row.get("OMRÅDE") or row.get("area") or row.get("district")
        age = row.get("ALDER") or row.get("age") or row.get("alder")
        value = row.get("value") or row.get("valore") or row.get("popolazione")
        if area is None or value is None:
            continue
        try:
            value = float(value)
        except (TypeError, ValueError):
            continue
        if age in (None, "IALT", "I alt", "Total"):
            continue
        shares.setdefault(area, 0.0)
        shares[area] = (shares[area] or 0.0) + value
    return shares


def _read_seed(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _update_seed(path: Path, shares: dict[str, float | None]) -> None:
    """Sostituisce i valori population_gen_z in seed_data.py con quelli reali."""
    text = _read_seed(path)
    for district, share in shares.items():
        if share is None:
            continue
        new_value = round(share * 100, 2)
        pattern = re.compile(
            rf'(\n    \{{[^\n]*\n        "name": "{re.escape(district)}",[^\n]*\n        "population_gen_z": )\d+',
            re.DOTALL,
        )
        text, n = pattern.subn(lambda m: m.group(1) + str(new_value), text, count=1)
        if n == 0:
            print(f"[fetch_demographics] AVVISO: distretto '{district}' non trovato in seed_data.py", file=sys.stderr)
    path.write_text(text, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Scarica dati demografici reali da StatBank per i distretti di Copenhagen."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Aggiorna seed_data.py con i valori scaricati (esegui solo dopo aver verificato i numeri).",
    )
    parser.add_argument(
        "--list-tables",
        action="store_true",
        help="Elenca le tabelle StatBank disponibili per scoprire i codici corretti.",
    )
    args = parser.parse_args()

    if args.list_tables:
        list_available_tables()
        return

    if not TABLE_POPULATION:
        print(
            "[fetch_demographics] ERRORE: TABLE_POPULATION non configurato. "
            "Apri scripts/fetch_demographics.py e imposta il codice tabella corretto "
            "dopo averlo cercato su api.statbank.dk (usa --list-tables per esplorare).",
            file=sys.stderr,
        )
        sys.exit(1)

    # Esempio di chiamata: popolazione per distretto, anno, età
    variables = [
        {"code": VAR_AREA, "values": COPENHAGEN_DISTRICTS},
        {"code": VAR_TIME, "values": [REFERENCE_YEAR]},
        {"code": VAR_AGE, "values": ["*", "20-29", "30-39"]},  # da verificare
    ]

    try:
        data = fetch_statbank_data(TABLE_POPULATION, variables)
    except Exception:
        sys.exit(1)

    rows = _extract_values(data)
    shares = compute_gen_z_share(rows)

    print(json.dumps(shares, ensure_ascii=False, indent=2))
    print("\n[fetch_demographics] Dati scaricati. Verifica i numeri sopra prima di usare --apply.")

    if args.apply:
        _update_seed(SEED_PATH, shares)
        print(f"[fetch_demographics] seed_data.py aggiornato ({SEED_PATH}).")


if __name__ == "__main__":
    main()