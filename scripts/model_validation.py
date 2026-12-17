#!/usr/bin/env python3
"""Model validation for the Copenhagen Re-Commerce CPI (TODO 3.08).

Fully offline: no database, no API, no secrets. Reads the seed data from
``seed_data.py`` and the per-profile weights from ``cpi_engine.py``.

Runs three analyses:
  1. Sensitivity analysis on the weights (±10 / ±20 / ±30 %): does the Top-3
     change when a pillar weight is perturbed?
  2. Rank stability across profiles: Spearman correlation of district
     positions between every pair of business profiles.
  3. Reality check: do high-CPI districts correspond to under-served areas
     (high market_gap_score = few existing second-hand shops) or to already
     saturated ones (low market_gap_score)?

Output: a markdown report printed to stdout.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from typing import Any

from cpi_engine import BUSINESS_PROFILES, calculate_dynamic_cpi
from seed_data import INITIAL_ZONES, compute_demographics_score

PILLARS = ("waste", "demo", "gap")
PILLAR_LABELS = {"waste": "Supply", "demo": "Demographics", "gap": "Market Gap"}


def _prepare_zones() -> list[dict[str, Any]]:
    """Attach a computed ``demographics_score`` to every seed zone."""
    zones: list[dict[str, Any]] = []
    for z in INITIAL_ZONES:
        zone = dict(z)
        zone["demographics_score"] = compute_demographics_score(zone)
        zones.append(zone)
    return zones


def _manual_cpi(zone: dict[str, Any], weights: dict[str, float]) -> float:
    """Recompute CPI with arbitrary weights (used for sensitivity analysis)."""
    waste = float(zone.get("waste_supply_score", 5.0))
    demo = float(zone.get("demographics_score", 5.0))
    gap = float(zone.get("market_gap_score", 5.0))
    return waste * weights["waste"] + demo * weights["demo"] + gap * weights["gap"]


def _ranking(zones: list[dict[str, Any]], profile: str) -> list[tuple[str, float]]:
    scored = [
        (z["name"], calculate_dynamic_cpi(z, business_type=profile)["cpi_score"])
        for z in zones
    ]
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def _ranking_with_weights(
    zones: list[dict[str, Any]], weights: dict[str, float]
) -> list[tuple[str, float]]:
    scored = [(z["name"], round(_manual_cpi(z, weights), 2)) for z in zones]
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def _spearman(pos_a: dict[str, int], pos_b: dict[str, int]) -> float:
    districts = list(pos_a.keys())
    n = len(districts)
    if n < 2:
        return 1.0
    sum_d2 = 0
    for d in districts:
        d_diff = pos_a[d] - pos_b[d]
        sum_d2 += d_diff * d_diff
    denom = n * (n * n - 1)
    if denom == 0:
        return 1.0
    return round(1 - (6 * sum_d2) / denom, 4)


def _sensitivity(
    zones: list[dict[str, Any]], profile: str
) -> dict[str, Any]:
    """Vary each pillar weight by ±10 / ±20 / ±30 %, renormalise, check Top-3."""
    base_weights = BUSINESS_PROFILES[profile]["weights"]
    base_top3 = [name for name, _ in _ranking(zones, profile)[:3]]
    results: dict[str, dict[str, Any]] = {
        pillar: {} for pillar in PILLARS
    }
    for pillar in PILLARS:
        for pct in (10, 20, 30):
            for sign in (-1, 1):
                key = f"{sign * pct:+d}%"
                new_weights = dict(base_weights)
                delta = base_weights[pillar] * pct / 100.0 * sign
                new_weights[pillar] = round(base_weights[pillar] + delta, 4)
                total = sum(new_weights.values())
                new_weights = {k: round(v / total, 4) for k, v in new_weights.items()}
                mod_top3 = [
                    name for name, _ in _ranking_with_weights(zones, new_weights)
                ][:3]
                changed = mod_top3 != base_top3
                results[pillar][key] = {
                    "weights": new_weights,
                    "top3": mod_top3,
                    "top3_changed": changed,
                }
    return {"base_top3": base_top3, "variations": results}


def _stability_matrix(zones: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    profiles = list(BUSINESS_PROFILES.keys())
    positions: dict[str, dict[str, int]] = {}
    for p in profiles:
        ranking = _ranking(zones, p)
        positions[p] = {name: i + 1 for i, (name, _) in enumerate(ranking)}
    matrix: dict[str, dict[str, float]] = {}
    for pa in profiles:
        matrix[pa] = {}
        for pb in profiles:
            if pa == pb:
                matrix[pa][pb] = 1.0
            else:
                matrix[pa][pb] = _spearman(positions[pa], positions[pb])
    return matrix


def _reality_check(zones: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Compare high-CPI districts with market_gap_score (shops already present)."""
    rows: list[dict[str, Any]] = []
    for z in zones:
        profile_results = {}
        for profile in BUSINESS_PROFILES:
            cpi = calculate_dynamic_cpi(z, business_type=profile)["cpi_score"]
            profile_results[profile] = cpi
        max_cpi = max(profile_results.values())
        best_profile = max(profile_results, key=lambda k: profile_results[k])
        gap = float(z["market_gap_score"])
        # Low gap = many shops already present = saturated. High gap = opportunity.
        if gap <= 3.0:
            saturation = "saturated (many shops)"
        elif gap >= 7.0:
            saturation = "underserved (few shops)"
        else:
            saturation = "moderate"
        rows.append(
            {
                "name": z["name"],
                "max_cpi": round(max_cpi, 2),
                "best_profile": best_profile,
                "market_gap": gap,
                "saturation": saturation,
                "waste_supply": float(z["waste_supply_score"]),
                "demographics": float(z["demographics_score"]),
            }
        )
    rows.sort(key=lambda r: r["max_cpi"], reverse=True)
    return rows


def _fmt_pct(weights: dict[str, float]) -> str:
    return ", ".join(
        f"{PILLAR_LABELS[k]} {int(round(v * 100))}%" for k, v in weights.items()
    )


def build_report(zones: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    lines.append("# CPI Model Validation Report (TODO 3.08)")
    lines.append("")
    lines.append("Generated offline from `seed_data.py` and `cpi_engine.py`. No database,")
    lines.append("no API, no external data. Seed values are hand-assigned (see TODO 2.09).")
    lines.append("")

    # ---- Baseline rankings ----
    lines.append("## 1. Baseline Top-5 per business profile")
    lines.append("")
    for profile, meta in BUSINESS_PROFILES.items():
        ranking = _ranking(zones, profile)
        lines.append(f"### {profile} — {meta['label']}")
        lines.append(f"Weights: {_fmt_pct(meta['weights'])}")
        for i, (name, score) in enumerate(ranking[:5], 1):
            lines.append(f"{i}. {name} — {score}")
        lines.append("")

    # ---- Sensitivity ----
    lines.append("## 2. Sensitivity analysis (Top-3 stability under weight perturbation)")
    lines.append("")
    lines.append("Each pillar weight is perturbed by ±10 / ±20 / ±30 % and the weights")
    lines.append("are renormalised to sum to 1. The column ``Top-3 changed`` shows")
    lines.append("whether the Top-3 ranking changes vs the baseline.")
    lines.append("")
    lines.append(
        "| Profile | Pillar | Perturbation | New weights | Baseline Top-3 | New Top-3 | Top-3 changed |"
    )
    lines.append("|---------|--------|--------------|-------------|----------------|-----------|---------------|")
    for profile in BUSINESS_PROFILES:
        sens = _sensitivity(zones, profile)
        base_top3_str = ", ".join(sens["base_top3"])
        for pillar, variations in sens["variations"].items():
            for pert, data in variations.items():
                w_str = _fmt_pct(data["weights"])
                new_top3_str = ", ".join(data["top3"])
                changed = "YES" if data["top3_changed"] else "no"
                lines.append(
                    f"| {profile} | {PILLAR_LABELS[pillar]} | {pert} | {w_str} | "
                    f"{base_top3_str} | {new_top3_str} | {changed} |"
                )
        lines.append("")

    # ---- Rank stability ----
    lines.append("## 3. Rank stability across profiles (Spearman correlation)")
    lines.append("")
    lines.append("1.00 = identical ranking; 0.00 = no correlation.")
    lines.append("")
    matrix = _stability_matrix(zones)
    profiles = list(BUSINESS_PROFILES.keys())
    header = "|        | " + " | ".join(profiles) + " |"
    separator = "|--------|" + "|".join(["-------"] * len(profiles)) + "|"
    lines.append(header)
    lines.append(separator)
    for pa in profiles:
        row = [f"{pa}"]
        for pb in profiles:
            row.append(f"{matrix[pa][pb]:.2f}")
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")

    # ---- Reality check ----
    lines.append("## 4. Reality check: high CPI vs existing second-hand shops")
    lines.append("")
    lines.append("``market_gap_score`` is inverse-normalised: low = many shops already")
    lines.append("present (saturated), high = few shops (opportunity). If the CPI is")
    lines.append("honest, high-CPI districts should tend toward high market gap.")
    lines.append("")
    lines.append(
        "| District | Max CPI | Best profile | Market gap | Waste supply | Demographics | Reading |"
    )
    lines.append("|----------|---------|--------------|------------|--------------|--------------|---------|")
    for r in _reality_check(zones):
        lines.append(
            f"| {r['name']} | {r['max_cpi']} | {r['best_profile']} | "
            f"{r['market_gap']} | {r['waste_supply']} | {r['demographics']} | "
            f"{r['saturation']} |"
        )
    lines.append("")

    # ---- Conclusions ----
    lines.append("## 5. Conclusions and limits")
    lines.append("")
    lines.append("- The CPI is a deterministic weighted sum of three 0-10 pillars;")
    lines.append("  weights are per-profile design choices (see D-028), not empirically")
    lines.append("  validated (TODO 3.09 still pending interviews/desk research).")
    lines.append("- Sensitivity analysis above shows whether each profile's Top-3 is")
    lines.append("  robust to weight perturbation; 'YES' means the ranking is fragile.")
    lines.append("- Rank stability (Spearman) shows how much districts change position")
    lines.append("  between business models; low correlation means the model discriminates")
    lines.append("  strongly between profiles.")
    lines.append("- The reality check compares computed CPI with observed second-hand shop")
    lines.append("  density (market_gap_score from OpenStreetMap via copenhagen_stats.py).")
    lines.append("  A district with high CPI but low gap is flagged as saturated: the CPI")
    lines.append("  would recommend an already-crowded area.")
    lines.append("- Limits: seed values are hand-assigned placeholders until Phase 3")
    lines.append("  pipelines replace them with real sourced data (TODO 3.03/3.04/3.05).")
    lines.append("  No causal claim is made; this is a ranking tool, not a forecast.")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    zones = _prepare_zones()
    print(build_report(zones))


if __name__ == "__main__":
    main()