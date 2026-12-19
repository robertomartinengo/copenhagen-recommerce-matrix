# DECISIONS

Why the project is the way it is. One entry per decision: what, why, what was discarded, status.
Companion file: `TODO.md`.

Reconstructed from the codebase and the Supabase table definitions on 2026-11-05.
Reasons marked "(inferred)" were not stated by the author: confirm or delete them.
Add a new entry (next free number) at the end of every important session, and never rewrite history:
if a decision changes, add a new entry and mark the old one "Superseded by D-0XX".

## D-001 CPI = weighted sum of three 0-10 pillars, with weights per business profile
- Status: Accepted in code; documentation out of date.
- Decision: `calculate_dynamic_cpi` in `cpi_engine.py` uses four independent weight sets
  (waste / demo / gap): vintage_premium 0.20/0.40/0.40, kilo_sale 0.50/0.30/0.20,
  upcycling 0.40/0.20/0.40, curated_vintage 0.33/0.33/0.34. Each row sums to 1.
- Reason: the best district depends on the business model (inferred). Covered by
  `test_business_type_changes_ranking`.
- Discarded: single fixed weights 0.40 / 0.35 / 0.25. They are still described in README,
  `docs/core_strategy.md` and the Project instructions, but do not exist in the code.
- Open: the weight values themselves are not yet justified (see TODO 3.09).

## D-002 CPI is computed at read time, not stored
- Status: Accepted.
- Decision: the API recomputes the CPI per request and per profile. The stored `cpi_score` column is a legacy baseline.
- Open: see D-003, because the stored value is currently used as an input.

## D-003 Demographics pillar has no real input (known defect)
- Status: Defect, to be fixed (TODO 1.02).
- Fact (confirmed from the schema): `copenhagen_zones` has no `demographics_score` column.
  `calculate_dynamic_cpi` falls back to the stored `cpi_score`, so the Demographics pillar is
  actually an old overall CPI. In the dashboard it is even the already-overwritten API value.
  `population_gen_z` and `avg_income_dkk` are only displayed.
- Planned decision (to confirm): derive Demographics from the share of 18-35 residents and
  income, with an explicit documented formula; remove the silent fallback.
- Do not present the Demographics pillar as "Gen Z + income" in any pitch or statement until this is fixed.

## D-004 Telegram bot runs inside the API process
- Status: Under review.
- Reason: a single free Render web service (inferred).
- Costs: the bot stops when the free service sleeps; synchronous PDF/Gemini work blocks the shared
  event loop; `docker-compose.yml` also defines a separate `telegram-bot` service, so the token can be polled twice.

## D-005 Leads are written directly from the bot to Supabase
- Status: Accepted. `POST /leads` in `main.py` is unused and is to be removed or protected.
- Fact (confirmed from the schema): `leads` has no unique constraint on `telegram_user_id` and
  no consent or notice-version columns.

## D-006 Gemini is used only for the report commentary, with a deterministic fallback
- Status: Accepted.
- Decision: `ai_reporter.py` produces ~70 words of text from four numbers; any error or empty
  answer falls back to a template. The model comes from `GEMINI_MODEL`.
- Facts: the default model is `gemini-3.8-flash` (Stable on Google AI Studio, available on the free tier with rate limits). No personal data is sent to the model.
- Honest framing: the AI does not compute the CPI. It writes commentary on top of a deterministic index.

## D-007 PyDeck ColumnLayer instead of a GeoJSON choropleth
- Status: Accepted.
- Reason: 3D columns are readable with few districts (inferred).
- Fact: `copenhagen_districts.geojson` exists but is unused, and its polygons are rough rectangles, not official boundaries.

## D-008 Map and theme follow the browser theme
- Status: Accepted in code. A light browser gets a light basemap, a dark browser a dark one.
  The Project instructions say the opposite: fix the instructions, not the code, unless Rob says otherwise.
- Implementation: `st-theme` with fallbacks to `st.context.theme.type` and `theme.base`.

## D-009 Budget zero
- Status: Hard constraint.
- Stack: Render free, Supabase free, Streamlit Community Cloud, Gemini free tier, GitHub Actions, Telegram.
- Known limits: Render free sleeps after 15 minutes without traffic; Supabase free pauses after about a week
  of inactivity; Streamlit Cloud sleep policy and Gemini free-tier quotas to be verified.

## D-010 Zone data is hand-curated
- Status: Open.
- Fact: all values come from `INITIAL_ZONES` in `seed_data.py` (which currently does not run). No source is documented.
- Rule: do not cite Open Data DK, Statistikbank or OpenStreetMap as data sources until a pipeline
  that really uses them exists (TODO Phase 3).

## D-011 Repository licence changed from MIT to Proprietary (All Rights Reserved)
- Status: Accepted.
- Decision: the repository is no longer open source. The `LICENSE` file now grants
  no rights to use, copy, modify, merge, publish, distribute, sublicense, or sell
  the software without prior written permission from the copyright holder.
- Reason: protect the startup's intellectual property and prevent unauthorized
  replication of the Copenhagen Re-Commerce Matrix platform.
- Discarded: MIT License (permissive, allows free reuse and commercial exploitation).
- Consequence: "Proprietary formula" wording in `docs/core_strategy.md` is now
  consistent with the licence. The CPI formula remains public in code but the
  software itself is closed source.

## D-012 Supabase access model: RLS on, no public policies, server-side key only
- Status: Accepted 2026-11-05; the lead insert from the bot still has to be tested (TODO 1.16).
- Fact found in a review: both tables had RLS off and `anon`/`authenticated` held every privilege
  (including delete and truncate), so anyone with the public key could read or alter the leads.
- Decision: RLS enabled on `leads` and `copenhagen_zones`, all privileges revoked from `anon` and
  `authenticated`, no policies. Only the backend (API and bot) talks to the database, with the
  secret key stored in Render and in the local `.env`, never in the repo, chat or screenshots.
- Discarded: policies that let `anon` insert leads directly (they would allow public writes and spam).
- Consequence: if a browser client ever talks to Supabase (e.g. user login, TODO 4.10), policies per user must be designed first.

## D-013 Multi-city schema: cities, zones, zone_metrics

- Status: Accepted (TODO 3.01).
- Decision: migration `20261115122335_3.01_multicity_schema.sql` adds `cities` (dimension), `zones` (FK to `cities`, `district_code` UNIQUE per city), and `zone_metrics` (dated snapshots for time series). Legacy `copenhagen_zones` keeps `district_code` UNIQUE and gains a nullable `city_id` column; existing rows are preserved and moved into the new model without data loss. `supabase/schema.sql` updated to final state.
- Reason: a new city must mean new rows, not new code; the CPI needs dated, per-city data to be meaningful (Time series, Saturation index).
- Discarded: adding a `city` column directly on `copenhagen_zones` without normalisation (would duplicate city metadata); creating separate tables per city.
- Consequence: the API (`main.py`, `cpi_engine.py`) still reads `copenhagen_zones`; multi-city reads through `zones`/`cities` are left for Phase 3+ work (3.02+). `district_code` remains UNIQUE per city, not globally.

## D-014 Removal of public setup and deployment instructions
- Status: Accepted.
- Decision: all getting-started documentation, local setup commands, Dockerfile,
  docker-compose.yml, and .env.example values have been removed or emptied from
  the repository. The README no longer contains clone, install, or run instructions.
- Reason: prevent third parties from replicating or running a copy of the platform
  without authorization. Deployment and onboarding are handled privately.
- Discarded: keeping public README setup sections, .env.example with variable names,
  Dockerfile, and docker-compose.yml for one-click container deployment.

## D-015 LLM autorouting with free-tier fallback chain
- Status: Accepted.
- Decision: `ai_reporter.py` no longer calls Gemini directly. It uses `autorouting.py`,
  which tries providers in order: Google Gemini (google-genai SDK), Groq (HTTP API),
  OpenRouter (HTTP API, free models only). If all fail, a deterministic template
  fallback is used (existing `_fallback_narrative`). API keys are read from
  environment variables (`GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`)
  and never committed.
- Reason: Nemotron (Cline Free) is only for the user inside the IDE, not for the
  project code. Cloud free tiers have quotas; an automatic fallback chain prevents
  the report generation from stopping when one provider hits its limit.
- Discarded: Ollama local on CPU (too slow on this hardware, see hardware review);
  direct single-provider dependency (single point of failure).
- Consequence: `google-genai` remains a dependency; `httpx` (already present) is
  used for Groq and OpenRouter HTTP calls.

## D-016 Demographics score derivation for CPI pillar
- Status: Accepted.
- Decision: the Demographics pillar of the CPI is derived from `population_gen_z`
  and `avg_income_dkk` using min-max normalisation on [0, 10] over the observed
  values of the 11 Copenhagen zones, then combined as
  `demographics_score = 0.6 * gen_z_normalised + 0.4 * income_normalised`.
- Reason: population share is the primary demographic driver for second-hand retail;
  income is a corrective factor. Weights 60/40 reflect that. Min-max normalisation
  avoids the bug where absolute `population_gen_z` automatically favoured populous
  districts.
- Discarded: using raw `population_gen_z` (favours populous districts by construction,
  see TODO 1.02); using only income (ignores population density); using only
  population (ignores purchasing power).
- Consequence: `cpi_score` column in `copenhagen_zones` becomes a legacy baseline
  only. It is not dropped (destructive change requires explicit user confirmation).
  `calculate_dynamic_cpi` raises `ValueError` if `demographics_score` is missing
  instead of silently falling back to `cpi_score`.

## D-017 CPI computed only in the API, not in the dashboard
- Status: Accepted.
- Decision: `calculate_dynamic_cpi` is called exclusively in `main.py` (endpoint
  `/zones`). `dashboard.py` no longer imports or calls it; it reads the already
  computed `cpi_score` from the API response and only adds dashboard-specific
  fields (coordinates, elevation, fill color, labels).
- Reason: eliminates double computation. The API is the single source of truth
  for the CPI value per business profile; the dashboard is a pure consumer.
- Discarded: keeping local recalculation in `dashboard.py` (redundant, wastes
  compute, creates risk of divergence between API and dashboard values).
- Consequence: the dashboard depends on the API returning `cpi_score`; if the
  API is unreachable, the dashboard shows an error instead of computing locally.

## D-018 GDPR consent and data minimisation for leads
- Status: Accepted.
- Decision: before writing any personal data (`full_name`, `email`,
  `telegram_user_id`) to `leads`, the bot must obtain explicit consent with a
  clear privacy notice. The table must store `consent_version`, `consent_at`,
  `privacy_notice_url` alongside the personal fields. No sensitive data
  (phone numbers beyond Telegram ID, addresses, documents) is stored or sent
  to AI models. A `DELETE /leads/{telegram_user_id}` endpoint must exist for
  the right to erasure, with an audit log of who/what/when (no personal data
  inside the log). Leads older than 12 months are anonymised (name/email
  replaced with NULL, metadata kept for stats).
- Reason: GDPR compliance (consent, data minimisation, right to be forgotten,
  storage limitation) is mandatory for any personal-data processing, even in
  an early-stage product with no paying users yet.
- Discarded: writing leads without consent (illegal); storing phone numbers
  or addresses (unnecessary minimisation breach); sending personal data to
  Gemini (prohibited by .clinerules rule 10).
- Consequence: `leads` schema needs an additive migration (new columns are
  nullable so existing rows stay valid); bot must gate the lead funnel behind
  a consent step before saving.
Only verifiable facts. Add one line after each significant fix or trade-off.

- 2026-11-05: the same zone data produces different rankings for four business models (proved by `test_business_type_changes_ranking`).
- 2026-11-05: the PDF report keeps working when the AI service fails, thanks to a tested fallback.
- 2026-11-05: a security review found the leads table readable and deletable with the public key; row-level security was enabled and the privileges revoked the same day.
- 2026-11-07: CI pipeline configured with dedicated development dependencies (requirements-dev.txt) and strict linting/typing checks (ruff + mypy); 26 unit tests passing.
- 2026-11-08: LLM autorouting implemented (Gemini → Groq → OpenRouter → deterministic fallback) via `autorouting.py`; `ai_reporter.py` updated accordingly.
- 2026-11-10: PDF rendering and its AI narration run in a worker thread, verified by a thread-ID test; 26 offline tests pass.
- 2026-11-10: the bot gates lead persistence on explicit consent and the database mutation/audit path is implemented with an additive migration pending production deployment.
- 2026-11-10: `/start` added as a ConversationHandler fallback and `conversation_timeout=300` set (task 1.10); handler extracted into `build_conv_handler()` for testability; 27 tests pass.
- 2026-11-10: `httpx` timeout raised from 10 s to 30 s with one retry via `_fetch_with_retry()` (task 1.11); applied to all 3 bot-to-API calls to survive Render cold starts.
- 2026-11-10: Duplicate bot polling eliminated (task 1.12); `_bot_task` reference in `main.py` lifespan prevents duplicate starts on reload, `_telegram_app` in `bot.py` enables clean shutdown via `stop_telegram_bot()`.
- 2026-11-11: Lead deduplication and unique constraint (task 1.13); migration `20261111000000_dedupe_leads_unique_telegram_user_id.sql` deduplicates existing rows, adds `UNIQUE (telegram_user_id)`, and makes `insert_lead_with_consent` an upsert.
- 2026-11-11: Security hardening (tasks 1.17-1.19): `POST /leads` endpoint removed from `main.py`; CORS `allow_credentials` set to `False`; no PII or secrets found in `bot.py`/`database.py` logs.
- 2026-11-15: Multi-city schema migration 20261115122335_3.01_multicity_schema.sql applied: `cities`, `zones`, `zone_metrics` tables created; `copenhagen_zones` keeps `district_code` UNIQUE and gains `city_id`; `supabase/schema.sql` updated to final state.

## D-019 Consent-aware, auditable lead persistence
- Status: Implemented in code; production migration pending.
- Decision: lead writes, deletion, and 12-month anonymisation go through
  PostgreSQL functions in `supabase/migrations/20261110215036_add_gdpr_lead_consent.sql`.
  The insert function rejects missing consent metadata and writes an audit event
  in the same transaction. The audit table contains action, actor, timestamp,
  and affected-row count only. The bot offers explicit accept/decline controls
  before collecting personal data. The API deletion endpoint requires the
  `LEAD_DELETE_TOKEN` header; `/delete_my_data` lets a Telegram user delete
  their own record directly.
- Reason: application-only checks can be bypassed or fail between validation and
  persistence. Database functions make consent, mutation, and audit atomic while
  preserving RLS and server-only credentials.
- Discarded: direct `table("leads").insert(...)` without consent metadata;
  unauthenticated public deletion; storing lead IDs or field values in logs.
- Consequences: `leads` gains nullable `consent_version`, `consent_at`, and
  `privacy_notice_url` columns. Retention is 12 months, after which identifying
  fields are anonymized while aggregate metadata is retained. The migration must
  be applied and the service-role key verified before production use.

## D-020 CPI pillar formulas (Supply, Demographics, Market Gap)

- Status: Accepted (TODO 3.02).
- Decision: each CPI pillar is a 0-10 score derived via min-max normalisation
  within a city. Supply (`waste_supply_score`): inputs = textile waste density,
  collection bins/sorting points, recoverable material volume; output = higher
  = more supply. Demographics (`demographics_score`): inputs = `population_gen_z`
  (18-35 count) and `avg_income_dkk`; formula = `0.6 * gen_z_norm + 0.4 *
  income_norm` (D-016). Market Gap (`market_gap_score`): inputs = resident
  population, existing second-hand shops, textile collection points; output =
  higher = larger unmet market opportunity.
- Reason: makes the CPI computation honest and auditable; each pillar has
  explicit inputs, normalization and output scale instead of magic numbers.
- Discarded: using raw absolute counts without normalization (favours populous
  districts by construction, see TODO 1.02).
- Consequences: `docs/core_strategy.md` documents all three pillar formulas;
  current seed values remain hand-assigned placeholders until Phase 3 data
  pipeline (3.03, 3.04, 3.05) replaces them with real sourced data.

## D-021 Danish open data sources verified for Demographics (TODO 3.03)

- Status: Accepted (sources identified; values not yet replaced).
- Decision: StatBank API (api.statbank.dk) is free, CC 4.0 BY, no registration
  required, commercial use allowed with source citation. Copenhagen municipality
  Statistikbank (kk.statistikbank.dk) table KKBEF2 provides population by
  district, sex, 10-year age groups (20-29, 30-39) and origin; districts match
  those in `seed_data.py` (Indre By, Østerbro, Nørrebro, Vesterbro/Kongens
  Enghave, Valby, Vanløse, Brønshøj-Husum, Bispebjerg, Amager Øst, Amager Vest).
- Reason: confirms real, zero-cost data sources exist before replacing hand-written
  seed values (budget zero rule).
- Discarded: replacing hand-written values with invented numbers (prohibited).
- Consequences: 3.03 marked `[~]` (partly done). Sources verified; values in
  `seed_data.py` remain hand-assigned until a batch job downloads real data via
  API and computes the 18-35 share. Still missing: income source per district
  (per capita vs household not yet determined).

## D-022 Demographics pillar uses KKBEF1 share of 18-35 residents (TODO 3.03 completed)

- Status: Accepted (2026-12-05).
- Decision: the Demographics pillar input `population_gen_z` in `seed_data.py`
  is now the share (%) of residents aged 18-35 per district, computed from
  Copenhagen Municipality Statistikbank table KKBEF1
  ("Population by marital status, age, sex, district and time", period 2026Q4,
  CPR register). Data downloaded manually from
  https://kk.statistikbank.dk/ on 2026-12-05 (two CSVs: one for ages 18-35, one
  for total population). Formula: `share_18_35 = population(18-35) / population(total) * 100`.
  `scripts/fetch_demographics.py` configured with TABLE_POPULATION="KKBEF1",
  VAR_AREA="OMRÅDE", VAR_TIME="TID", VAR_AGE="ALDER",
  REFERENCE_YEAR="2026Q4", AGE_YOUNG_CODES=18..35; ready for automated monthly
  refresh via `.github/workflows/update-demographics.yml`.
- Reason: using the share (not the absolute count) avoids favouring populous
  districts by construction (see TODO 1.02, D-016). KKBEF1 provides exact
  single-year ages (18..35) instead of 10-year bands, and is free (CC 4.0 BY,
  no registration).
- Discarded: KKBEF2 (discontinued); FOLK1A (municipality level, not district);
  absolute population counts (favour populous districts).
- Consequences: `population_gen_z` values replaced with real shares
  (Indre By 37.85, Østerbro 36.88, Nørrebro 44.59, Vesterbro/Kongens Enghave
  39.31, Valby 38.68, Vanløse 32.78, Brønshøj-Husum 27.26, Bispebjerg 42.04,
  Amager Øst 40.00, Amager Vest 37.89). Frederiksberg has no KKBEF1 row
  (separate municipality) and keeps a hand-assigned value pending a source.
  District-level income (`avg_income_dkk`) still hand-assigned: no free
  district-level income API found yet. 3.03 marked `[x]` in TODO.md.


## D-023 Automated demographic refresh (KKBEF1 via manual CSV, FOLK1A via API)

- Status: Accepted (2026-12-05).
- Decision: `copenhagen_stats.py` downloads population data automatically every run:
  - Copenhagen 10 bydele from kk.statistikbank.dk table KKBEF1 via CSV files in `data/input/` (downloaded manually because kk.statistikbank.dk blocks automated POST requests).
  - Frederiksberg from api.statbank.dk table FOLK1A (municipality 147, separate municipality, fully automatic via API).
  - Share 18-35 computed as pop(18-35) / pop(total) * 100.
  - `seed_data.py` updated via `--apply` flag.
- Reason: user requires zero manual number entry every quarter. No free district-level income API exists; `avg_income_dkk` remains hand-assigned pending a source. kk.statistikbank.dk has no public REST API and blocks automated form POST, so CSV download is the only viable path.
- Discarded: continuing with `scripts/fetch_demographics.py` calling `api.statbank.dk` directly (no district-level data for bydele); form POST scraping on kk.statistikbank.dk (server returns 500, blocks automation).
- Consequences: `scripts/fetch_demographics.py` is now a thin wrapper delegating to `copenhagen_stats.main()`. The GitHub Actions workflow `.github/workflows/update-demographics.yml` should call `copenhagen_stats.py --apply` on a monthly schedule. District-level income remains the one missing automated data source.
- Status: Superseded by D-024 (2026-12-10). KKBEF1 is now downloaded automatically via Playwright headless browser, no manual CSV placement required.


## D-024 Automated KKBEF1 download via Playwright headless browser

- Status: Accepted (2026-12-10).
- Decision: `copenhagen_stats.py` downloads KKBEF1 population data automatically on every run by scraping the kk.statistikbank.dk ASP statbank5a form with Playwright (Chromium headless):
  - Opens https://kk.statistikbank.dk/statbank5a/SelectVarVal/Define.asp?Maintable=KKBEF1&PLanguage=1
  - Selects grouping1="District", then var1 codes 1001-1010 (the 10 Copenhagen bydele)
  - Selects var2 (kon) = TOT, var3 (alder) = TOT + ages 18-35 (values "18".."35"), var4 (civilstand) = TOT, var5 (Tid) = index 0 (latest quarter)
  - Clicks Forward (SHOW TABLE), then on the results page checks "Codes in sep. columns" (name='dbl'), selects "Semicolon sep. (*.csv)" (name='fileformatid', value='6'), clicks submit1 and intercepts the download
  - Saves to data/input/copenaghen_popolazione.csv (encoding cp1252)
  - Parser extracts quarter from row 6 field 3 (e.g. 2026Q4), reads "Age total" row for district totals and "18 year".."35 year" rows for young population from columns 4-13
- Reason: user requires fully automatic data refresh with zero manual CSV download every quarter. kk.statistikbank.dk has no public REST API and blocks server-side form POST (HTTP 500), so headless browser automation is the only viable zero-cost path.
- Discarded: manual CSV download in data/input/ (D-023, now superseded); direct api.statbank.dk calls (no district-level bydele data).
- Consequences: `copenhagen_stats.py` now includes `ensure_playwright()` and `download_kkbef1_csv()`; `scripts/fetch_demographics.py` remains a thin wrapper; `requirements.txt` adds playwright==1.65.3; `scarica_copenaghen.py` is a standalone test script for the download flow. Limitation: the ASP statbank5a form selectors may change, requiring selector updates.


## D-025 District-level income: Frederiksberg via INDKP101, Copenhagen bydele not available (KKIND1 does not exist)

- Status: Accepted (2026-12-10).
- Decision: average disposable income (`avg_income_dkk`) for Frederiksberg (code 147) is downloaded automatically from Statistics Denmark StatBank API table INDKP101:
  - OMRÅDE = 147 (Frederiksberg)
  - ENHED = 116 (Average income for all people, DKK)
  - KOEN = MOK (Sex total)
  - INDKOMSTTYPE = 100 (Disposable income)
  - Tid = latest year available (2025)
  - Result: 355,651 DKK, written to seed_data.py via `_update_seed_income()`.
- Reason: user requires fully automatic data refresh with zero manual entry. INDKP101 is a free API (CC 4.0 BY, no registration) and provides Frederiksberg as a separate municipality (code 147).
- Discarded: table KKIND1 (municipal income by district) — verified via Playwright inspection of https://kk.statistikbank.dk/statbank5a/SelectVarVal/Define.asp?Maintable=KKIND1&PLanguage=1: the page returns 0 select elements (table does not exist). Also absent from api.statbank.dk table list. Direct api.statbank.dk calls cannot provide the 10 Copenhagen bydele (national API has municipality level only, not bydele).
- Consequences: `avg_income_dkk` for Frederiksberg is now automated (355,651 DKK, year 2025). `avg_income_dkk` for the 10 Copenhagen bydele remains hand-assigned in `seed_data.py` because no free district-level income API exists. This is documented honestly in TODO.md and DECISIONS.md; no invented numbers are used.


## D-026 District-level income fully automated: KKIND3 for Copenhagen bydele, INDKP101 for Frederiksberg

- Status: Accepted (2026-12-10).
- Decision: average disposable income (`avg_income_dkk`) for all 11 districts is now fully automated:
  - 10 Copenhagen bydele (codes 1001-1010): downloaded via Playwright (Chromium headless) scraping kk.statistikbank.dk table KKIND3 ("Income for persons (14 years +) by district, unit, sex and type of income"). Selections: District = 1001-1010, UNIT = "003" (Average income for people with the type of income, DKK), SEX = TOT, TYPE OF INCOME = "02" (Disposable income), YEAR = index 0 (latest year, dynamic, never hardcoded). Saved to data/input/copenaghen_reddito.csv (encoding cp1252).
  - Frederiksberg (code 147): downloaded via Statistics Denmark StatBank API table INDKP101. Selections: OMRÅDE=147, ENHED=121 (Average income for people with the type of income, DKK), KOEN=MOK, INDKOMSTTYPE=100 (Disposable income), Tid="(1)" (latest period, dynamic).
- Reason: user requires fully automatic data refresh with zero manual entry every period. KKIND3 provides district-level average income for all Copenhagen bydele; INDKP101 provides Frederiksberg as a separate municipality. No year is hardcoded anywhere: KKIND3 uses index 0 (latest year), INDKP101 uses Tid="(1)" (latest period).
- Discarded: KKIND1 (does not exist on kk.statistikbank.dk or api.statbank.dk, verified via Playwright); hardcoding year values (would break when new data is published).
- Consequences: all 11 districts now have both population_gen_z and avg_income_dkk updated automatically by `copenhagen_stats.py --apply`. `seed_data.py` comment for avg_income_dkk updated to reflect automatic sourcing. `requirements.txt` already includes playwright==1.65.3. Limitation: ASP statbank5a form selectors may change, requiring selector updates.


## D-027 waste_supply_score and market_gap_score fully automated: WFS + OpenStreetMap

- Status: Accepted (2026-12-10).
- Decision: `waste_supply_score` and `market_gap_score` for all 10 Copenhagen bydele are now fully automated in `copenhagen_stats.py`:
  - Boundaries: downloaded from Københavns Kommune WFS (`k101:bydel`, EPSG:4326), saved to `data/input/copenaghen_bydel.geojson`. Properties `bydel_nr` (1-10) map to district codes 1001-1010 via +1000; `navn` maps to seed_data.py names.
  - POI: downloaded from OpenStreetMap Overpass API (area = Københavns Kommune), filtering `shop=second_hand|charity` and `amenity=recycling` with `recycling:clothes=yes`/`recycling:textiles=yes`. Saved to `data/input/osm_second_hand_textile.json`.
  - Spatial join: shapely `prepared.contains()` assigns each point (node lat/lon or way/relation center) to its containing bydel polygon.
  - Scores: `waste_supply_score` = direct min-max normalisation (0-10) on textile collection points per 1000 inh. (more points = higher supply). `market_gap_score` = inverse min-max normalisation (0-10) on second-hand/charity shops per 1000 inh. (fewer shops = higher gap).
  - Frederiksberg (code 147) is NOT in the WFS (separate municipality), so its
boundary is obtained from OpenStreetMap Overpass (relation "Frederiksberg
Kommune", admin_level=7) with a bounding-box fallback if Overpass is rate-limited.
POI for Frederiksberg are downloaded via Overpass (area = "Frederiksberg
Kommune"). Scores are normalised together with the 10 Copenhagen bydele.
- Reason: user requires fully automatic data refresh with zero manual entry for all scores, including supply and market gap. WFS + OSM are free, zero-budget sources.
- Discarded: hardcoding scores (would be dishonest, no real source); using national API for district-level income/shop data (not available at bydele level).
- Consequences: all 10 Copenhagen bydele now have population_gen_z, avg_income_dkk, waste_supply_score, and market_gap_score updated automatically by `copenhagen_stats.py --apply`. `seed_data.py` comments updated. `requirements.txt` includes shapely==2.0.6. Limitations: Overpass fair use (respect rate limits, monthly batch job recommended), ODbL attribution required, WFS/OSM selectors may change.

## D-028 Justificazione dei pesi dei profili di business (TODO 3.09)

- Status: Accepted (giustificazione di prodotto scritta; validazione empirica pendente).
- Decision: i pesi di `BUSINESS_PROFILES` in `cpi_engine.py` sono scelte di progettazione basate sul modello di business di ciascun profilo, non su dati empirici da interviste o desk research.
  - `vintage_premium` (Boutique/Lusso): waste 0.20, demo 0.40, gap 0.40. Una boutique di lusso punta su una clientela benestante e giovane (alta Demografia) e su zone con poca offerta di concorrenza diretta (alto Market Gap); l'approvvigionamento di rifiuti tessili è meno rilevante perché acquista merce selezionata, non scarti.
  - `kilo_sale` (Mercatino a Peso): waste 0.50, demo 0.30, gap 0.20. La vendita al chilo dipende dal volume di materiale di scarto disponibile (alta Supply) e da una clientela giovane sensibile al prezzo (media Demografia); la concorrenza conta poco perché il modello è a prezzo fisso al peso.
  - `upcycling` (Laboratorio Sartoriale): waste 0.40, demo 0.20, gap 0.40. Il laboratorio ha bisogno di materiale tessile da trasformare (alta Supply) e di zone con poca concorrenza di prodotti upcycled (alto Gap); la Demografia conta meno perché il prodotto è di nicchia e non legato all'età.
  - `curated_vintage` (Pop-Up/Curated): waste 0.33, demo 0.33, gap 0.34. Pesi bilanciati: il pop-up curato ha bisogno di un po' di tutto: approvvigionamento, clientela giovanile e spazi con poca offerta concorrenziale.
- Reason: ogni profilo business premia il pilastro più rilevante al proprio modello (inferred). Coperto da `test_business_type_changes_ranking`.
- Discarded: pesi fissi unici 0.40/0.35/0.25 (non esistono in codice, vedi D-001).
- Consequences: i pesi sono arbitrari e non validati (vedono TODO 3.09: "Interview or desk research"). Non presentarli come scientifici in pitch o dichiarazioni finché non ci sono riscontri da utenti reali.

## D-029 Commercial real estate: no zero-cost public API found (TODO 3.10)

- Status: Accepted (verifica fatta; nessun dato inserito).
- Decision: nessuna fonte pubblica gratuita con API utilizzabile è stata trovata per i dati immobiliari commerciali per distretto di Copenaghen.
  - Ejendomstorvet: l'accesso a udbuds- e omsætningsstatistik è riservato a membri paganti (Erhvervsmæglerbasen); "Data fra Ejendomstorvets database må ikke videregives eller sælges". L'API/integrazione è menzionata solo per membri/annoncører. Non è budget zero.
  - Lokaleportalen.dk: pubblica statistiche m2-pris per locali commerciali in affitto (per città, comune, regione), ma "Fuld adgang til servicen kræver et løbende abonnement"; nessuna API pubblica gratuita confermata.
- Reason: verifica fatta su Ejendomstorvet e Lokaleportalen.dk (2026-12-10). Nessuna delle due soddisfa il requisito "usable API at zero cost".
- Discarded: inserire numeri di affitto al m2 inventati in `seed_data.py` (vietato dalla regola di onestà del progetto).
- Consequences: 3.10 è segnata come verificata ma non implementata con dati reali. Non si aggiungono colonne o numeri di affitto finché non si trova una fonte pubblica gratuita citabile. La task resta riapribile quando una fonte zero-cost sarà disponibile.

## D-030 CPI model validation results (TODO 3.08)

- Status: Accepted (script + test added; results below are from the seed data, hand-assigned).
- Decision: `scripts/model_validation.py` runs fully offline (no DB, no API, no secrets) and produces: (a) baseline Top-5 per business profile; (b) sensitivity analysis perturbing each pillar weight by ±10 / ±20 / ±30 % and checking if the Top-3 changes; (c) Spearman rank-stability matrix across profiles; (d) reality check comparing max CPI per district with `market_gap_score` (low = saturated, high = underserved).
- Key findings from the current seed data:
  - `kilo_sale` vs `vintage_premium` rankings diverge strongly (Spearman 0.35): the model discriminates between business models.
  - `upcycling` vs `curated_vintage` are nearly identical (Spearman 0.99): these two profiles are not well separated by the current weights.
  - Sensitivity: several Top-3s flip at ±20/30 % perturbation (e.g. `vintage_premium` Supply ±30 %, Demographics -30 %; `curated_vintage` Market Gap -20/-30 %). The Top-3 is not robust to large weight changes — weights are design choices, not empirically validated (TODO 3.09 pending).
  - Reality check: Østerbro has high CPI (6.77 for kilo_sale) but market_gap 0.0 (saturated, many shops) — the CPI would recommend an already-crowded area. Vanløse has high CPI (7.43 for upcycling) and market_gap 9.48 (underserved) — consistent signal.
- Reason: ITU-grade validation requires showing sensitivity, stability, and grounding in observed data before the CPI is presented as decision support.
- Discarded: using scipy (not in requirements.txt, budget zero); Spearman implemented manually in pure Python.
- Consequences: 3.08 marked `[x]` in TODO.md; `test_model_validation.py` added as a smoke test. Validation must be re-run when Phase 3 replaces hand-assigned seed values with real sourced data.


## D-031 Pitch claims audit results (TODO 6.07)

- Status: Accepted (script + test added; document inconsistencies fixed).
- Decision: `scripts/pitch_claims_audit.py` runs fully offline (no DB, no API, no secrets) and cross-references `README.md` and `docs/core_strategy.md` against `cpi_engine.py`, `DECISIONS.md` and `TODO.md`. It checks: per-profile weight tables, CPI scale (0-10 not 0-100), removed claims (100% coverage, mypy 100%, Radar Chart, Premium tier, GeoJSON choropleth, Plotly), license badge vs text, Demographics share vs absolute count, and Supply/Market Gap data-source statements vs TODO completion.
- Inconsistencies found and fixed:
  1. `README.md`: badge said `license-MIT` but text and `LICENSE` say proprietary (D-011). Badge changed to `license-Proprietary`.
  2. `docs/core_strategy.md`: Demographics pillar said "absolute count of residents aged 18-35"; D-016/D-022 say `population_gen_z` is now the share (%). Corrected.
  3. `docs/core_strategy.md`: Supply pillar said "No real data source yet (see TODO 3.05)" but 3.05 is done (D-027). Updated to reflect `copenhagen_stats.py` automation.
  4. `docs/core_strategy.md`: Market Gap pillar said "No real data source yet (see TODO 3.04)" but 3.04 is done (D-027). Updated to reflect `copenhagen_stats.py` automation.
- Reason: every pitch claim must be traceable to code or a documented decision; no invented or stale numbers in customer-facing documents.
- Discarded: manually editing documents without a verification script (would drift again).
- Consequences: 6.07 marked `[x]` in TODO.md; `test_pitch_claims_audit.py` added as a smoke test; audit must be re-run whenever README, core_strategy.md or cpi_engine.py change.


## D-032 In-process TTL cache per l'endpoint /zones (TODO 5.03)

- Status: Accepted (implementato in `main.py`; test in `test_main.py`).
- Decision: `GET /zones` usa una `TTLCache` in-process (stdlib only, zero budget) con TTL 60 s e chiave `zones:<business_type>`. Entro il TTL la risposta è restituita dalla cache senza rieseguire la query a Supabase né il ricalcolo del CPI. Business_type diversi generano voci di cache separate. La cache è thread-safe (`threading.Lock`) ed espone `clear()` per i test.
- Reason: l'endpoint /zones è pubblico e i dati cambiano solo con il batch mensile di `copenhagen_stats.py`; una cache in-process riduce le chiamate a Supabase e il carico di CPU senza aggiungere moventi esterni (Redis è fuori budget e non giustificato da ~una dozzina di righe).
- Discarded: `cachetools` (nuova dependency, non necessaria per poche decine di voci); Redis (costo e complessità non giustificati); cache per endpoint `/` e `/zones/top` (troppo pochi benefici).
- Consequences: 5.03 segnata `[x]` in TODO.md; due nuovi test (`test_zones_cache_hit_same_business_type`, `test_zones_cache_miss_different_business_type`) verificano hit e miss. La cache è condivisa tra i test: `_zones_cache.clear()` va chiamato all'inizio di ogni test che tocca `/zones`.


### Narrative log (fatti verificabili per personal statement e pitch)
- 2026-11-05: stesso set di zone produce quattro ranking diversi a seconda del profilo di business (prova da `test_business_type_changes_ranking`).
- 2026-11-05: il PDF resta generabile anche quando il servizio AI fallisce, grazie al fallback deterministico testato.
- 2026-11-05: revisione di sicurezza ha trovato la tabella `leads` leggibile e cancellabile con la chiave pubblica; RLS attivata e privilegi revocati lo stesso giorno.
- 2026-11-07: CI configurata con `requirements-dev.txt`, ruff e mypy; 26 test unitari passanti.
- 2026-11-08: autorouting LLM implementato (Gemini → Groq → OpenRouter → fallback deterministico) in `autorouting.py`.
- 2026-11-10: rendering PDF e narrazione AI eseguiti in un worker thread (verificato con test sull'ID thread); 26 test offline passanti.
- 2026-11-10: il bot blocca la scrittura dei lead sul consenso esplicito; path di mutazione/audit implementato con migration additiva in attesa di deploy in produzione.
- 2026-11-10: `/start` aggiunto come fallback di `ConversationHandler` e `conversation_timeout=300` impostato; handler estratto in `build_conv_handler()`; 27 test passanti.
- 2026-11-10: timeout `httpx` portato da 10 s a 30 s con un retry (`_fetch_with_retry()`) sulle 3 chiamate API del bot per sopravvivere ai cold start di Render.
- 2026-11-10: polling duplicato del bot eliminato (`_bot_task` nel lifespan di `main.py`, `stop_telegram_bot()` nel blocco `finally`).
- 2026-11-11: deduplicazione lead e vincolo `UNIQUE (telegram_user_id)`; migration `20261111000000_dedupe_leads_unique_telegram_user_id.sql` applicata in produzione; `insert_lead_with_consent` diventa upsert.
- 2026-11-11: hardening sicurezza — endpoint `POST /leads` rimosso, CORS `allow_credentials=False`, nessun PII/segreto nei log di `bot.py`/`database.py`.
- 2026-11-15: migration multicity `20261115122335_3.01_multicity_schema.sql` applicata: tabelle `cities`, `zones`, `zone_metrics` create; `copenhagen_zones` mantiene `district_code` UNIQUE e guadagna `city_id`; `supabase/schema.sql` aggiornato allo stato finale.
- 2026-11-29: 33 test passanti (+6), copertura reale 65% (era 55%), `ruff check .` verde, `mypy` su 9 moduli verde (task 2.15, 2.16).
- 2026-12-10: `copenhagen_stats.py` automatizza KKBEF1 (Playwright su kk.statistikbank.dk), KKIND3 (reddito per i 10 bydele di Copenaghen), INDKP101 (reddito Frederiksberg via api.statbank.dk), Overpass (market_gap e waste_supply) e WFS (confini bydele). Tutti e 11 i distretti hanno population_gen_z, avg_income_dkk, waste_supply_score, market_gap_score aggiornati automaticamente, senza inserimento manuale (task 3.03, 3.04, 3.05; D-022 a D-027).
- 2026-12-10: D-028 aggiito: giustificazione di prodotto dei pesi dei quattro profili di business (inferred; validazione empirica da interviste/desk research ancora pendente) (task 3.09).
- 2026-12-10: D-030 aggiunto: model validation con `scripts/model_validation.py` (sensitivity ±10/20/30 %, Spearman stability, reality check vs market_gap_score) + `test_model_validation.py`; 34 test passanti, mypy e ruff verdi; 3.08 segnata [x] in TODO.md.
- 2026-12-10: D-031 aggiunto: pitch claims audit con `scripts/pitch_claims_audit.py`; 4 incoerenze trovate e corrette (badge licenza MIT→Proprietary, Demographics absolute count→share %, Supply/Market Gap "no real data source"→automatizzato); `test_pitch_claims_audit.py` aggiunto; audit esce 0; 6.07 segnata [x] in TODO.md.
- 2026-12-10: D-032 aggiunto: in-process TTL cache (60 s, per business_type) su `GET /zones` in `main.py`; due nuovi test di cache; `ruff` e `mypy` verdi; 37 test passanti; 5.03 segnata [x] in TODO.md.

## D-033 Hardening sicurezza RLS su tabelle Phase 3 (TODO 1.16)

- Status: Accepted (applicato su produzione Supabase `Copenhagen-Matrix-DB`, regione `eu-west-1`).
- Decision: Abilitato `ROW LEVEL SECURITY` su `public.cities`, `public.zones`, `public.zone_metrics`; revocati tutti i privilegi da `anon` e `authenticated` su queste tabelle; nessuna policy pubblica aggiunta (solo `service_role`, che bypassa RLS, può accedere).
- Reason: le tabelle Phase 3 erano esposte senza RLS e con tutti i privilegi (INSERT/SELECT/UPDATE/DELETE/TRUNCATE/REFERENCES/TRIGGER) per `anon` e `authenticated`, violando la regola progetto: nessuna tabella pubblica senza RLS e nessun privilegio ad `anon`/`authenticated`.
- Discarded: aggiungere policy SELECT per `anon` (esporrebbe dati delle zone a chiunque conosca la chiave pubblica).
- Consequences: 1.16 segnata `[x]` in TODO.md; `supabase/schema.sql` aggiornato con lo stato finale. La chiave usata da Render/API va verificata separatamente (task residua 1.16 punto c), mai incollata in chat).

- 2026-12-10: 1.16 chiusa — tutte e 6 le tabelle pubbliche hanno RLS attiva, nessuna policy pubblica, nessun privilegio per `anon`/`authenticated`; migration `20261211000000_harden_rls_phase3_tables` applicata e verificata con le tre query di controllo.

## D-035 Rate limiting pubblico con slowapi (TODO 5.02)

- Status: Accepted (implementato in `main.py`; test in `test_main.py`; dependency `slowapi==0.1.9` in `requirements.txt`).
- Decision: Le rotte pubbliche usate da dashboard e bot (`GET /zones`, `GET /zones/top`, `DELETE /leads/{telegram_user_id}`) sono protette da `slowapi` con `MemoryStorage` (in-process, zero budget). Limite: 30 richieste/minuto per `/zones` e `/zones/top`, 5 richieste/minuto per `DELETE /leads/{telegram_user_id}`. Chiave = indirizzo IP remoto (`get_remote_address`). Superato il limite, FastAPI risponde 429 via l'exception handler di slowapi. `GET /` resta aperto (health check).
- Reason: `slowapi` è gratuito, stdlib-friendly (solo `limits` come transitorio), e non aggiunge servizi esterni (Redis è fuori budget, vedi 5.03). Il limite è volontariamente moderato: i dati cambiano solo col batch mensile, quindi 30 req/min per IP sono più che sufficienti per l'uso legittimo.
- Discarded: `slowapi` con Redis storage (costo e complessità); limiti diversi per endpoint (troppo complessi per il beneficio marginale).
- Consequences: 5.02 segnata `[x]` in TODO.md; nuovo test `test_rate_limiting_429_after_excess_requests` verifica che oltre 30 req/min si ottenga 429. Fixture `_reset_rate_limiter` resetta lo storage prima di ogni test. La chiave API (5.01) e il rate limiting si applicano in sequenza: API key prima, poi rate limit.

## D-036 Error monitoring e structured logging (TODO 5.04)

- Status: Accepted (implementato in `main.py`; test in `test_main.py`; documentato in `DECISIONS.md`).
- Decision: Sentry free tier (Developer plan) dal 27/08/2025 offre 5k errori/mese, 5GB log applicativi, 5M spans, 50 session replay, 1 cron monitor, 1 uptime monitor, 1GB attachment. Non è stato aggiunto l'SDK Sentry per evitare una dipendenza e una DSN segreta aggiuntiva in questa fase. Al suo posto è implementato structured logging JSON in `main.py` (logger `cpi_matrix`, output JSON su stdout con `ts`, `level`, `logger`, `msg` e, per le richieste HTTP, `method`, `path`, `status_code`, `duration_ms`). Il path della query string viene scartato per evitare di registrare PII (email, telegram_user_id, district, ecc.). Nessun dato personale finisce nei log.
- Reason: Sentry è gratuito nei limiti sopra ma richiede configurazione di una chiave segreta (DSN) e un servizio esterno; il requisito minimo di 5.04 è "structured logs without PII", soddisfatto dallo structured logging nativo. Sentry può essere attivato in seguito impostando `SENTRY_DSN` e inizializzando l'SDK solo se presente.
- Discarded: `sentry-sdk` aggiunto a `requirements.txt` (dipendenza + segreto da gestire); invio di PII a Sentry (vietato dalle regole del progetto).
- Consequences: 5.04 segnata `[x]` in TODO.md; nuovi test `test_structured_logger_configured` e `test_log_request_middleware_no_pii`. `pytest` 43 passati, `ruff` verde, `mypy` su `cpi_engine.py schemas.py` verde.

## D-034 Protected API with shared X-API-Key header (TODO 5.01)

- Status: Accepted (implementato in `main.py`; test in `test_main.py`).
- Decision: Le rotte pubbliche usate da dashboard e bot (`GET /zones`, `GET /zones/top`, `DELETE /leads/{telegram_user_id}`) richiedono l'header `X-API-Key`. Il valore è letto da `API_KEY` (variabile d'ambiente); se non configurato (sviluppo locale) il controllo è saltato. La confronto usa `hmac.compare_digest` per evitare timing attack. `GET /` resta aperto come health check.
- Reason: un shared secret tra dashboard, bot e API è sufficiente ora e gratuito (TODO 5.01). JWT è rinviato a quando esiste auth end-user (4.10). Non si aggiungono nuove dependency (stdlib only).
- Discarded: `fastapi.security.HTTPBearer` / `OAuth2PasswordBearer` (sovradimensionato per ora); `slowapi` rate limiting (task separata 5.02).
- Consequences: 5.01 segnata `[x]` in TODO.md; tre nuovi test (`test_zones_requires_api_key`, `test_top_zone_requires_api_key`, `test_delete_lead_requires_api_key`) verificano 401 senza/sbagliata chiave e 200 con chiave corretta. La chiave API va configurata su Render/Streamlit come segreto (mai incollata in chat).

