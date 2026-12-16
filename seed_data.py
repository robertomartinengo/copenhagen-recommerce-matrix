import argparse
from database import supabase
from cpi_engine import calculate_dynamic_cpi

# ---------------------------------------------------------------------------
# Data provenance (see TODO 2.09)
# population_gen_z: share (%) of residents aged 18-35 in each district.
#                   Source: Copenhagen Municipality Statistikbank, table KKBEF1
#                   "Population by marital status, age, sex, district and time",
#                   period 2026Q4, CPR register. Downloaded automatically by
#                   copenhagen_stats.py via Playwright (KKBEF1 form) and
#                   Statistics Denmark StatBank API (FOLK1A for Frederiksberg).
#                   share_18_35 = population(18-35) / population(total) * 100.
# avg_income_dkk:   average annual disposable income in DKK.
#                   Source: Copenhagen Municipality Statistikbank table KKIND3
#                   (10 bydele) and Statistics Denmark StatBank API table INDKP101
#                   (Frederiksberg, code 147). Downloaded automatically by
#                   copenhagen_stats.py; no manual entry required.
# waste_supply_score: textile waste / supply pillar score 0-10.
#                     Auto: WFS bydel boundaries (kk.dk) + OSM recycling:clothes/textiles
#                     points per 1000 inh., min-max normalised. Updated by
#                     copenhagen_stats.py for all 11 districts (incl. Frederiksberg via
#                     Overpass boundary fallback).
# market_gap_score:   market gap / opportunity pillar score 0-10.
#                     Auto: WFS bydel boundaries (kk.dk) + OSM shop=second_hand/charity
#                     per 1000 inh., inverse min-max normalised (fewer shops = higher gap).
#                     Updated by copenhagen_stats.py for all 11 districts (incl. Frederiksberg
#                     via Overpass boundary fallback).
# district_code:      Danish 4-digit postal codes; suffixes like "E" in
#                     "DK-2300-E" are internal project labels, not official
#                     Danish administrative subdivisions.
# ---------------------------------------------------------------------------

INITIAL_ZONES = [
    {
        "name": "Indre By",
        "district_code": "DK-1000",
        "population_gen_z": 37.85,
        "avg_income_dkk": 413483,
        "waste_supply_score": 1.35,
        "market_gap_score": 3.03
    },
    {
        "name": "Nørrebro",
        "district_code": "DK-2200",
        "population_gen_z": 44.59,
        "avg_income_dkk": 264400,
        "waste_supply_score": 6.29,
        "market_gap_score": 1.18
    },
    {
        "name": "Vesterbro / Kongens Enghave",
        "district_code": "DK-1600",
        "population_gen_z": 39.31,
        "avg_income_dkk": 324092,
        "waste_supply_score": 4.24,
        "market_gap_score": 8.93
    },
    {
        "name": "Østerbro",
        "district_code": "DK-2100",
        "population_gen_z": 36.88,
        "avg_income_dkk": 353590,
        "waste_supply_score": 10.0,
        "market_gap_score": 0.0
    },
    {
        "name": "Amager Vest",
        "district_code": "DK-2300",
        "population_gen_z": 37.89,
        "avg_income_dkk": 316421,
        "waste_supply_score": 1.73,
        "market_gap_score": 10.0
    },
    {
        "name": "Amager Øst",
        "district_code": "DK-2300-E",
        "population_gen_z": 40.0,
        "avg_income_dkk": 306749,
        "waste_supply_score": 5.12,
        "market_gap_score": 7.16
    },
    {
        "name": "Valby",
        "district_code": "DK-2500",
        "population_gen_z": 38.68,
        "avg_income_dkk": 301509,
        "waste_supply_score": 3.47,
        "market_gap_score": 7.35
    },
    {
        "name": "Bispebjerg",
        "district_code": "DK-2400",
        "population_gen_z": 42.04,
        "avg_income_dkk": 261240,
        "waste_supply_score": 2.04,
        "market_gap_score": 7.26
    },
    {
        "name": "Vanløse",
        "district_code": "DK-2720",
        "population_gen_z": 32.78,
        "avg_income_dkk": 322982,
        "waste_supply_score": 7.27,
        "market_gap_score": 9.48
    },
    {
        "name": "Brønshøj-Husum",
        "district_code": "DK-2700",
        "population_gen_z": 27.26,
        "avg_income_dkk": 291945,
        "waste_supply_score": 0.0,
        "market_gap_score": 4.1
    },
    {
        "name": "Frederiksberg",
        "district_code": "DK-2000",
        "population_gen_z": 32.66,
        "avg_income_dkk": 357483,
        "waste_supply_score": 7.8,
        "market_gap_score": 5.5
    }
]

# ---------------------------------------------------------------------------
# Nota sui district_code
# I codici postali danesi sono composti da 4 cifre (es. 1000 per Indre By).
# I suffissi aggiuntivi (es. "E" in DK-2300-E per Amager Øst) sono valori
# interni inventati per distinguere sotto-zone o aree che condividono lo
# stesso codice postale ufficiale. Non corrispondono a una suddivisione
# amministrativa danese ufficiale: sono etichette locali del progetto.
# district_code è colonna UNIQUE in copenhagen_zones: usata come chiave
# di upsert in seed_data.py.
# ---------------------------------------------------------------------------

POPULATION_MIN: int = min(int(z["population_gen_z"]) for z in INITIAL_ZONES)  # type: ignore
POPULATION_MAX: int = max(int(z["population_gen_z"]) for z in INITIAL_ZONES)  # type: ignore
INCOME_MIN: float = min(float(z["avg_income_dkk"]) for z in INITIAL_ZONES)  # type: ignore
INCOME_MAX: float = max(float(z["avg_income_dkk"]) for z in INITIAL_ZONES)  # type: ignore


def _normalise_0_10(value: float, vmin: float, vmax: float) -> float:
    """Normalizza un valore su scala 0-10 usando min-max. Se vmin==vmax restituisce 5.0."""
    if vmax == vmin:
        return 5.0
    return round((value - vmin) / (vmax - vmin) * 10.0, 2)


def compute_demographics_score(zone: dict) -> float:
    """Calcola il punteggio Demographics (0-10) da population_gen_z e avg_income_dkk.

    Formula (vedi D-016): 0.6 * gen_z_normalised + 0.4 * income_normalised.
    La normalizzazione è min-max sui valori osservati nelle 11 zone di Copenhagen.
    """
    gen_z_norm = _normalise_0_10(zone["population_gen_z"], POPULATION_MIN, POPULATION_MAX)
    income_norm = _normalise_0_10(zone["avg_income_dkk"], INCOME_MIN, INCOME_MAX)
    return round(0.6 * gen_z_norm + 0.4 * income_norm, 2)


def run_seed(reset: bool = False):
    if reset:
        print("--> Modalità RESET: svuotamento tabella copenhagen_zones...")
        supabase.table("copenhagen_zones").delete().neq("id", 0).execute()
        print("--> Tabella svuotata.")
    else:
        print("--> Avvio upsert su copenhagen_zones (chiave: district_code)...")

    # Calcolo Demographics score per ogni zona (D-016)
    for zone in INITIAL_ZONES:
        zone["demographics_score"] = compute_demographics_score(zone)

    # Calcolo CPI baseline e preparazione dati
    prepared_data = []
    for zone in INITIAL_ZONES:
        score = calculate_dynamic_cpi(zone, business_type="curated_vintage")["cpi_score"]
        zone["cpi_score"] = score
        prepared_data.append(zone)

    if reset:
        supabase.table("copenhagen_zones").insert(prepared_data).execute()
        print(f"--> Seeding completato con successo! Inserite {len(prepared_data)} zone.")
    else:
        supabase.table("copenhagen_zones").upsert(
            prepared_data, on_conflict="district_code"
        ).execute()
        print(f"--> Upsert completato con successo! Elaborate {len(prepared_data)} zone.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Seed della tabella copenhagen_zones."
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Svuota la tabella prima di inserire (operazione distruttiva).",
    )
    args = parser.parse_args()
    run_seed(reset=args.reset)