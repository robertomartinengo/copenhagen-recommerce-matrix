# Project Retrospective

## Status and Date

**Paused — 2026-12-24.** Active development stopped after reviewing the project's business case and testing its main assumptions. The repository remains public as a historical record of the prototype.

## Original Idea and Motivation

The project explored whether public demographic, income and location data could help circular fashion and second-hand businesses compare potential locations in Greater Copenhagen. The motivation was a practical curiosity: could a small, explainable model turn scattered local data into a useful location comparison?

## What Was Built

- Python scripts collect and process demographic, income, district-boundary and OpenStreetMap inputs. The repository also contains CSV, GeoJSON and JSON input snapshots.
- `cpi_engine.py` combines Supply, Demographics and Market Gap scores into a 0–10 Circular Potential Index, with four sets of business-profile weights.
- `main.py` provides a FastAPI API; `dashboard.py` contains a Streamlit and PyDeck interface; `bot.py` contains a Telegram interface; `pdf_generator.py` builds reports.
- `ai_reporter.py` and `autorouting.py` provide optional generated narration with a deterministic template fallback.
- Test modules cover the API, bot, PDF, model validation and claims audit. The CI workflow is configured to run pytest, Ruff and mypy.

This inventory describes files in the repository. It does not confirm that hosted services are running or that the prototype is production-ready.

## Why the Business Model Did Not Work

The business model, as designed, did not have enough evidence to support a sustainable recurring service. The repository still lists customer interviews and pricing as open hypotheses. It therefore does not show that customers had a repeated need for these rankings or would pay for ongoing access.

The prototype could produce a location comparison and a report, but the planned data history was not in place: the repository's current-state notes say `zone_metrics` is empty and the API still reads from `copenhagen_zones`. Without a validated recurring customer task or a reliable history that makes repeated use more valuable, recurring revenue remained an assumption.

The repository also records that commercial property sources checked for the project did not offer a suitable zero-cost public API, and no rent figures were included. This is a product limitation documented in the project notes, not a claim about the full property-data market.

## Technical and Scope Findings

- The CPI weights were based on product rationale and were still awaiting empirical validation. The internal offline review recorded near-identical rankings for `upcycling` and `curated_vintage` (Spearman 0.99), and found that some top-three results changed when weights shifted.
- The documented min-max normalization is relative to districts within one city. The TODO identifies cross-city comparison as unresolved.
- The multi-city tables existed, but the repository notes say the data path had not been connected end to end and historical `zone_metrics` rows were absent.
- The prototype included data collection, scoring, an API, a dashboard, a bot, PDF reports and generated narration before customer discovery and pricing had been completed.

These findings come from `TODO.md`, `DECISIONS.md` and the documented offline model review. No live database or hosted deployment was checked for this retrospective.

## Key Takeaways

1. Confirm a repeat customer task and willingness to pay before building several ways to deliver the result.
2. Treat a weighted score as a hypothesis until independent evidence supports its inputs and weights.
3. Store dated inputs from the start if the product depends on trends or repeated comparisons.
4. Keep a prototype focused on its central decision until the need and data quality are clear.

## Conditions to Revisit

Reopening would make sense after customer discovery confirms a recurring location decision and a credible willingness to pay; the data pipeline writes dated, quality-checked records that the API actually uses; and independent evaluation shows that the CPI provides useful distinctions between business profiles. A focused pilot should test those conditions before more interfaces or features are added.

## Snapshot Reproducibility Note

The repository contains Python source, input snapshots and offline tests. The latest Git change to a tracked file under `data/input/` was 2026-12-16, so this snapshot does not promise data freshness after that date. Local data collection depends on external source availability; database, hosted app, bot and generated-narration behavior also depend on service configuration and access. The documentation-only pause update did not rerun tests or check live services.

The three workflows remain manually triggerable, but their scheduled triggers were disabled on 2026-12-24. The lead anonymization workflow uses Supabase credentials from GitHub secrets and runs `scripts/anonymize_leads.py` against an external Supabase database. No workflows were run as part of this pause update.
