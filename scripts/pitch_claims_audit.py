#!/usr/bin/env python3
"""Pitch claims audit (TODO 6.07).

Fully offline: no database, no API, no secrets. Cross-references README.md and
docs/core_strategy.md against cpi_engine.py, DECISIONS.md and TODO.md to flag
claims that are no longer true or not supported.

Exit code: 0 = all claims consistent; 1 = inconsistencies found.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def _cpi_weights() -> dict[str, dict[str, float]]:
    """Parse BUSINESS_PROFILES from cpi_engine.py without importing it."""
    text = _read("cpi_engine.py")
    block = text[text.index("BUSINESS_PROFILES"):text.index("def calculate_dynamic_cpi")]
    result: dict[str, dict[str, float]] = {}
    for m in re.finditer(
        r'"(\w+)":\s*\{\s*"label":\s*"([^"]*)",\s*"weights":\s*\{([^}]*)\}', block
    ):
        name, label, weights_text = m.groups()
        weights = {
            k.strip(): float(v)
            for k, v in re.findall(r'"(\w+)":\s*([0-9.]+)', weights_text)
        }
        result[name] = weights
    return result


def audit() -> list[str]:
    issues: list[str] = []
    readme = _read("README.md")
    strategy = _read("docs/core_strategy.md")
    todo = _read("TODO.md")

    weights = _cpi_weights()

    # --- 1. Weights table consistency -------------------------------------
    for profile, w in weights.items():
        label_map = {
            "vintage_premium": "Vintage Premium",
            "kilo_sale": "Kilo Sale",
            "upcycling": "Upcycling",
            "curated_vintage": "Curated Vintage",
        }
        expected_label = label_map[profile]
        for doc_name, text in (("README.md", readme), ("docs/core_strategy.md", strategy)):
            m = re.search(
                rf"\| {re.escape(expected_label)} \|[\s\S]*?\|([0-9.]+) \|[\s\S]*?\|([0-9.]+) \|[\s\S]*?\|([0-9.]+) \|[\s\S]*?\|([0-9.]+) \|",
                text,
            )
            if m:
                doc_w = {
                    "waste": float(m.group(1)),
                    "demo": float(m.group(2)),
                    "gap": float(m.group(3)),
                }
                if doc_w != w:
                    issues.append(
                        f"WEIGHT MISMATCH in {doc_name}: {profile} "
                        f"documented {doc_w}, code has {w}"
                    )
                break

    # --- 2. CPI scale ------------------------------------------------------
    for doc_name, text in (("README.md", readme), ("docs/core_strategy.md", strategy)):
        if re.search(r"0\s*[-–]\s*100", text):
            issues.append(f"{doc_name}: mentions 0-100 scale; code uses 0-10 (D-001/D-008).")

    # --- 3. Removed / never-existing claims --------------------------------
    removed_claims = {
        "100% test coverage": "100% test coverage",
        "100% coverage": "100% coverage",
        "mypy 100%": "mypy 100%",
        "Radar Chart": "Radar Chart",
        "Premium tier": "Premium tier",
        "GeoJSON choropleth": "GeoJSON choropleth",
        "Plotly": "Plotly",
    }
    for doc_name, text in (("README.md", readme), ("docs/core_strategy.md", strategy)):
        for claim in removed_claims:
            if re.search(claim, text, re.IGNORECASE):
                issues.append(
                    f"{doc_name}: stale claim '{claim}' still present "
                    f"(removed per TODO 2.07/2.08/2.10)."
                )

    # --- 4. License consistency -------------------------------------------
    if re.search(r"license-MIT", readme, re.IGNORECASE):
        license_text = _read("LICENSE")
        if "Proprietary" in license_text or "proprietary and confidential" in readme.lower():
            issues.append(
                "README.md: badge says 'license-MIT' but README text and LICENSE "
                "say proprietary (D-011). Badge and text disagree."
            )

    # --- 5. Demographics: share vs absolute count -------------------------
    if re.search(r"absolute count", strategy, re.IGNORECASE):
        issues.append(
            "docs/core_strategy.md: Demographics pillar says 'absolute count of "
            "residents aged 18-35'; D-016/D-022 say population_gen_z is now the "
            "share (%) of 18-35 residents (TODO 3.03)."
        )

    # --- 6. Supply / Market Gap data source -------------------------------
    supply_done = "- [x] **3.05 Supply data.**" in todo
    gap_done = "- [x] **3.04 Market Gap from OpenStreetMap (Overpass).**" in todo
    if supply_done and re.search(r"No real data source yet.*3\.05", strategy, re.IGNORECASE):
        issues.append(
            "docs/core_strategy.md: Supply pillar says 'No real data source yet "
            "(see TODO 3.05)' but TODO 3.05 is done (D-027)."
        )
    if gap_done and re.search(r"No real data source yet.*3\.04", strategy, re.IGNORECASE):
        issues.append(
            "docs/core_strategy.md: Market Gap pillar says 'No real data source yet "
            "(see TODO 3.04)' but TODO 3.04 is done (D-027)."
        )

    return issues


def main() -> None:
    issues = audit()
    print("# Pitch Claims Audit (TODO 6.07)")
    print("")
    print("Cross-referencing `README.md` and `docs/core_strategy.md` against")
    print("`cpi_engine.py`, `DECISIONS.md` and `TODO.md`. Fully offline.")
    print("")
    if not issues:
        print("✅ No inconsistencies found. All claims are consistent with code and decisions.")
        sys.exit(0)
    print(f"❌ {len(issues)} inconsistency(ies) found:")
    print("")
    for i, issue in enumerate(issues, 1):
        print(f"{i}. {issue}")
    sys.exit(1)


if __name__ == "__main__":
    main()