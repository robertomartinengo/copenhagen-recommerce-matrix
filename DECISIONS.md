# DECISIONS

Architectural and product decisions for **Copenhagen Re-Commerce Matrix**.
Companion file: `TODO.md`. Keep entries concise (`Status`, `Decision`, `Reason`, `Discarded`, `Consequences`). Never delete or renumber old IDs; mark replaced choices `Superseded by D-0XX`. Reasons marked `(inferred)` were reconstructed from code.

---

## Index

| ID | Short title | Area | Lines |
|---|---|---|---|
| `D-001` | Dynamic CPI weighted sum per business profile | Core Model | L52-L57 |
| `D-002` | CPI computed at read time, not stored | Core Model | L59-L62 |
| `D-003` | Missing `demographics_score` column (defect) | Core Model | L64-L67 |
| `D-004` | Telegram bot runs inside the API process | Core Model | L69-L73 |
| `D-005` | Leads written directly from bot to Supabase | Core Model | L75-L78 |
| `D-006` | Deterministic CPI + LLM commentary only | Core Model | L80-L83 |
| `D-007` | PyDeck ColumnLayer instead of GeoJSON choropleth | Core Model | L85-L88 |
| `D-008` | Map and UI follow browser theme | Core Model | L90-L93 |
| `D-009` | Budget zero (hard constraint) | Core Model | L95-L98 |
| `D-010` | Hand-curated seed data | Core Model | L100-L103 |
| `D-011` | Repository licence changed from MIT to Propri... | Licensing, Security, Privacy | L109-L112 |
| `D-012` | Supabase access model: RLS on, server-side ke... | Licensing, Security, Privacy | L114-L117 |
| `D-013` | Multi-city schema (`cities`, `zones`, `zone_m... | Licensing, Security, Privacy | L119-L123 |
| `D-014` | Removal of public setup/deployment instructions | Licensing, Security, Privacy | L125-L127 |
| `D-015` | Multi-provider free-tier LLM autorouting | Licensing, Security, Privacy | L129-L132 |
| `D-016` | Demographics score formula | Licensing, Security, Privacy | L134-L138 |
| `D-017` | Single source of truth for CPI computation | Licensing, Security, Privacy | L140-L143 |
| `D-018` | GDPR consent, minimisation & 12-month retention | Licensing, Security, Privacy | L145-L147 |
| `D-019` | Consent-aware, auditable lead persistence | Licensing, Security, Privacy | L149-L153 |
| `D-020` | CPI pillar definitions | Data Pipeline | L159-L161 |
| `D-021` | Danish open data sources verified | Data Pipeline | L163-L165 |
| `D-022` | Demographics pillar uses KKBEF1 18-35 share (%) | Data Pipeline | L167-L170 |
| `D-023` | Semi-manual KKBEF1 CSV refresh | Data Pipeline | L172-L174 |
| `D-024` | Automated KKBEF1 download via Playwright | Data Pipeline | L176-L179 |
| `D-025` | Frederiksberg income via INDKP101 (KKIND1 abs... | Data Pipeline | L181-L183 |
| `D-026` | Full district income automation (KKIND3 + IND... | Data Pipeline | L185-L188 |
| `D-027` | Supply & Market Gap automation (WFS + OpenStr... | Data Pipeline | L190-L193 |
| `D-028` | Business profile weight rationale (unvalidated) | Data Pipeline | L195-L198 |
| `D-029` | Commercial real estate: no zero-cost public API | Data Pipeline | L200-L203 |
| `D-030` | Offline CPI model validation | Data Pipeline | L205-L209 |
| `D-031` | Offline pitch claims audit | Data Pipeline | L211-L214 |
| `D-032` | In-process TTL cache on `GET /zones` | Platform, Security Hardening | L220-L223 |
| `D-033` | RLS hardening on Phase 3 tables | Platform, Security Hardening | L225-L227 |
| `D-034` | Shared `X-API-Key` protection | Platform, Security Hardening | L229-L232 |
| `D-035` | Public rate limiting with `slowapi` | Platform, Security Hardening | L234-L237 |
| `D-036` | Structured JSON logging (no PII) | Platform, Security Hardening | L239-L241 |


## Core Model & Architecture

### D-001 Dynamic CPI weighted sum per business profile
- **Status:** Accepted.
- **Decision:** `calculate_dynamic_cpi` (`cpi_engine.py`) computes CPI (0-10) using 4 weight sets (waste / demo / gap): `vintage_premium` 0.20/0.40/0.40, `kilo_sale` 0.50/0.30/0.20, `upcycling` 0.40/0.20/0.40, `curated_vintage` 0.33/0.33/0.34.
- **Reason:** Best location depends on business model (inferred). Verified by `test_business_type_changes_ranking`.
- **Discarded:** Single fixed weights 0.40/0.35/0.25 (stale docs removed).
- **Consequences:** Weights are design choices pending empirical validation (TODO `3.09`, D-028).

### D-002 CPI computed at read time, not stored
- **Status:** Accepted.
- **Decision:** The API recomputes CPI per request and `business_type`. DB `cpi_score` is legacy baseline only.
- **Consequences:** No stale precomputed rankings when profiles change.

### D-003 Missing `demographics_score` column (defect)
- **Status:** Superseded by D-016 (fixed 2026-11).
- **Decision:** Originally `calculate_dynamic_cpi` fell back to stored `cpi_score` because `copenhagen_zones` lacked `demographics_score`.
- **Consequences:** Resolved via D-016 (`demographics_score` column added; fallback removed in `cpi_engine.py`). Note: `pdf_generator.py` still retains a legacy fallback (TODO `1.29`).

### D-004 Telegram bot runs inside the API process
- **Status:** Accepted (single free-tier service).
- **Reason:** Budget zero on Render free tier (inferred).
- **Discarded:** Separate worker process / Docker Compose bot service.
- **Consequences:** Bot sleeps with Render; CPU/IO-heavy PDF/AI runs in `asyncio.to_thread` (TODO `1.06`). Clean lifecycle managed via `_bot_task` in `main.py` lifespan (TODO `1.12`).

### D-005 Leads written directly from bot to Supabase
- **Status:** Accepted.
- **Decision:** Unused open `POST /leads` removed from `main.py`. Bot writes via atomic RPC `insert_lead_with_consent` (D-019).
- **Consequences:** Smaller public API surface.

### D-006 Deterministic CPI + LLM commentary only
- **Status:** Accepted (updated by D-015).
- **Decision:** AI never computes CPI. `ai_reporter.py` generates ~70 words of B2B commentary with a deterministic template fallback. Default Gemini model: `gemini-3.8-flash` (env `GEMINI_MODEL`). No PII in prompts.
- **Consequences:** Honest pitch framing: deterministic index + optional AI narrative layer.

### D-007 PyDeck ColumnLayer instead of GeoJSON choropleth
- **Status:** Accepted.
- **Reason:** 3D columns stay legible with 11 districts (inferred).
- **Discarded:** Unused approximate `copenhagen_districts.geojson` (removed in TODO `2.14`).

### D-008 Map and UI follow browser theme
- **Status:** Accepted.
- **Decision:** `dashboard.py` uses `st-theme` with fallbacks (`st.context.theme.type`, `theme.base`) so light/dark browser themes match CARTO basemap.
- **Consequences:** Consistent Executive styling (salvia `#6E8E80`, 16 px radius).

### D-009 Budget zero (hard constraint)
- **Status:** Accepted.
- **Decision:** Free tiers only: Render, Supabase, Streamlit Community Cloud, Gemini/Groq/OpenRouter free tiers, GitHub Actions, Telegram.
- **Consequences:** Must handle Render sleep (~15 min), Supabase inactivity pause (~7 d), Streamlit hibernation (12 h), and LLM quotas.

### D-010 Hand-curated seed data
- **Status:** Superseded by D-022, D-024, D-026, D-027.
- **Decision:** Originally all `INITIAL_ZONES` values were hand-assigned placeholders.
- **Consequences:** All 4 inputs for all 11 districts are now sourced by `copenhagen_stats.py` (audit stale doc strings tracked in TODO `1.33`).

---

## Licensing, Security, Privacy & Routing

### D-011 Repository licence changed from MIT to Proprietary
- **Status:** Accepted.
- **Decision:** `LICENSE` is All Rights Reserved (closed source). README badge updated to `license-Proprietary`.
- **Discarded:** MIT License.

### D-012 Supabase access model: RLS on, server-side key only
- **Status:** Accepted (2026-11-05; extended to Phase 3 tables by D-033).
- **Decision:** RLS enabled on all public tables, zero public policies, all privileges revoked from `anon` and `authenticated`. Only backend (`service_role`) accesses DB.
- **Discarded:** Public `anon` insert policies on `leads`.

### D-013 Multi-city schema (`cities`, `zones`, `zone_metrics`)
- **Status:** Accepted (migration `20261115122335_3.01_multicity_schema.sql`).
- **Decision:** Normalized `cities`, `zones` (`UNIQUE(city_id, district_code)`), and `zone_metrics` (`UNIQUE(zone_id, metric, snapshot_date)`). Legacy `copenhagen_zones` retained with nullable `city_id`.
- **Discarded:** Duplicating city metadata on `copenhagen_zones` or creating per-city tables.
- **Consequences:** API still reads `copenhagen_zones`; pipeline/API cutover tracked in TODO `3.11`.

### D-014 Removal of public setup/deployment instructions
- **Status:** Accepted.
- **Decision:** Public clone/install/Docker deployment guides and real `.env.example` values omitted/emptied to prevent unauthorized replication.

### D-015 Multi-provider free-tier LLM autorouting
- **Status:** Accepted (`autorouting.py`).
- **Decision:** Fallback chain: Gemini (`google-genai`) -> Groq -> OpenRouter (free models) -> deterministic template (`ai_reporter.py`). Keys via env only; no PII sent.
- **Discarded:** Single-provider dependency; local CPU Ollama (too slow).

### D-016 Demographics score formula
- **Status:** Accepted.
- **Decision:** `demographics_score = 0.6 * gen_z_norm + 0.4 * income_norm` (0-10 min-max across the 11 zones). Missing `demographics_score` raises `ValueError` in `calculate_dynamic_cpi`.
- **Discarded:** Absolute `population_gen_z` count (favoured populous districts) and `cpi_score` fallback.
- **Consequences:** `population_gen_z` is now a `%` share (DB/schema/UI type & label alignment tracked in TODO `1.24`, `1.27`). Legacy `cpi_score` column kept until explicit drop approval.

### D-017 Single source of truth for CPI computation
- **Status:** Accepted.
- **Decision:** Only `main.py` calls `calculate_dynamic_cpi`. `dashboard.py` is a pure consumer of `/zones`.
- **Consequences:** Eliminated double computation; **regression found 2026-12-19**: `dashboard.py` must pass `business_type` query param (TODO `1.25`).

### D-018 GDPR consent, minimisation & 12-month retention
- **Status:** Accepted.
- **Decision:** Explicit consent required before storing `leads` (`consent_version`, `consent_at`, `privacy_notice_url`, `contact_consent`). No phone/address/documents; no PII to LLMs. Erasure via `/delete_my_data` and protected `DELETE /leads/{telegram_user_id}`. Anonymise PII after 12 months.

### D-019 Consent-aware, auditable lead persistence
- **Status:** Accepted (migrations applied to prod 2026-11-15).
- **Decision:** Lead insert/upsert, delete, and 12-month anonymisation execute via `SECURITY DEFINER` PostgreSQL RPCs with atomic writes to PII-free `leads_audit`.
- **Discarded:** Direct `table("leads").insert(...)` and unauthenticated deletes.
- **Consequences:** Bot `contact_consent` prompt and silent RPC error handling still need fixing (TODO `1.28`).

---

## Data Pipeline & Validation

### D-020 CPI pillar definitions
- **Status:** Accepted (`docs/core_strategy.md`).
- **Decision:** Three 0-10 pillars normalized via min-max within a city: Supply (`waste_supply_score`), Demographics (`demographics_score`, D-016), Market Gap (`market_gap_score`).

### D-021 Danish open data sources verified
- **Status:** Superseded by D-022.
- **Decision:** Verified StatBank API (`api.statbank.dk`, CC 4.0 BY, free) and `kk.statistikbank.dk` for district-level demographics.

### D-022 Demographics pillar uses KKBEF1 18-35 share (%)
- **Status:** Accepted (2026-12-05).
- **Decision:** `population_gen_z` = `pop(18-35) / pop(total) * 100` from Copenhagen Statistikbank table KKBEF1 (CPR register, 10 bydele) + Statistics Denmark FOLK1A (Frederiksberg, municipality 147).
- **Discarded:** Discontinued KKBEF2; absolute counts.

### D-023 Semi-manual KKBEF1 CSV refresh
- **Status:** Superseded by D-024.
- **Decision:** Manual CSV drop in `data/input/` because `kk.statistikbank.dk` returned HTTP 500 on direct form POST.

### D-024 Automated KKBEF1 download via Playwright
- **Status:** Accepted (2026-12-10).
- **Decision:** `copenhagen_stats.py` scrapes KKBEF1 ASP `statbank5a` form via headless Chromium, saves `data/input/copenaghen_popolazione.csv` (`cp1252`).
- **Consequences:** Zero manual downloads; fragile if ASP selectors change (drift checks tracked in TODO `3.12`).

### D-025 Frederiksberg income via INDKP101 (KKIND1 absent)
- **Status:** Superseded by D-026 (kept for KKIND1 finding).
- **Decision:** Verified `KKIND1` does not exist on `kk.statistikbank.dk`; automated Frederiksberg (147) via StatBank API `INDKP101`.

### D-026 Full district income automation (KKIND3 + INDKP101)
- **Status:** Accepted (2026-12-10).
- **Decision:** 10 bydele via Playwright scraping `KKIND3` (`UNIT=003`, `SEX=TOT`, disposable income, dynamic latest year) -> `data/input/copenaghen_reddito.csv`. Frederiksberg via `INDKP101` (`Tid=(1)`).
- **Consequences:** Zero hardcoded years; all 11 districts have automated income.

### D-027 Supply & Market Gap automation (WFS + OpenStreetMap)
- **Status:** Accepted (2026-12-10).
- **Decision:** Copenhagen boundaries from WFS `k101:bydel` (`EPSG:4326`); Frederiksberg boundary from OSM Overpass (`admin_level=7`, bbox fallback). POI via Overpass: `shop=second_hand|charity` (inverse min-max per 1k inh. -> `market_gap_score`) and `amenity=recycling` with `recycling:clothes|textiles=yes` (direct min-max per 1k inh. -> `waste_supply_score`). Spatial join via `shapely`.
- **Consequences:** Monthly batch recommended (Overpass fair use). ODbL attribution required (TODO `4.16`).

### D-028 Business profile weight rationale (unvalidated)
- **Status:** Accepted (product rationale only; empirical validation pending in TODO `3.09`).
- **Decision:** `vintage_premium` prioritizes Demo+Gap (0.40/0.40); `kilo_sale` prioritizes Supply (0.50); `upcycling` prioritizes Supply+Gap (0.40/0.40); `curated_vintage` is balanced (0.33/0.33/0.34).
- **Consequences:** Do not claim weights are empirically validated in pitches.

### D-029 Commercial real estate: no zero-cost public API
- **Status:** Accepted (checked 2026-12-10).
- **Decision:** Ejendomstorvet (paid member DB, redistribution forbidden) and Lokaleportalen.dk (subscription required) excluded. No rent figures inserted.
- **Consequences:** Explore free OSM proxies instead (TODO `3.15`).

### D-030 Offline CPI model validation
- **Status:** Accepted (`scripts/model_validation.py`).
- **Decision:** Pure-Python offline report: baseline Top-5, weight sensitivity (±10/20/30%), Spearman rank stability, and reality check vs `market_gap_score`.
- **Key findings:** `kilo_sale` vs `vintage_premium` diverge strongly (Spearman 0.35), but `upcycling` vs `curated_vintage` are nearly identical (Spearman 0.99). Several Top-3s flip at ±20/30%. Østerbro shows high CPI for `kilo_sale` despite `market_gap=0.0` (saturated); Vanløse shows high CPI + `market_gap=9.48` (underserved).
- **Consequences:** Re-run report and update script disclaimer after automated data refresh (TODO `1.33`, `3.14`).

### D-031 Offline pitch claims audit
- **Status:** Accepted (`scripts/pitch_claims_audit.py`).
- **Decision:** Cross-checks `README.md` and `docs/core_strategy.md` against `cpi_engine.py`, `DECISIONS.md`, `TODO.md`. Fixed 4 drifts (license badge, Demographics share vs count, Supply/Market Gap source notes).
- **Consequences:** Run whenever docs or `cpi_engine.py` change.

---

## Platform, Security Hardening & Observability

### D-032 In-process TTL cache on `GET /zones`
- **Status:** Accepted (`main.py`).
- **Decision:** Stdlib thread-safe `TTLCache` (60 s TTL, key `zones:<business_type>`).
- **Discarded:** Redis (overkill/cost) and `cachetools` (unneeded dependency).

### D-033 RLS hardening on Phase 3 tables
- **Status:** Accepted (migration `20261211000000_harden_rls_phase3_tables`, prod `eu-west-1`).
- **Decision:** Enabled RLS and revoked all privileges from `anon`/`authenticated` on `cities`, `zones`, `zone_metrics`. No public policies.

### D-034 Shared `X-API-Key` protection
- **Status:** Accepted (`main.py`).
- **Decision:** `verify_api_key` (`hmac.compare_digest`) guards `GET /zones`, `GET /zones/top`, `DELETE /leads/{telegram_user_id}`. `GET /` stays open. Skipped when `API_KEY` env is unset (local dev).
- **Consequences:** **Regression found 2026-12-19**: `dashboard.py` and `bot.py` must send `X-API-Key` (TODO `1.26`).

### D-035 Public rate limiting with `slowapi`
- **Status:** Accepted (`main.py`, `slowapi==0.1.9`).
- **Decision:** In-memory `Limiter` by remote IP: 30 req/min on `/zones` and `/zones/top`, 5 req/min on `DELETE /leads/{telegram_user_id}`. `GET /` exempt.
- **Discarded:** Redis storage.

### D-036 Structured JSON logging (no PII)
- **Status:** Accepted (`main.py`).
- **Decision:** JSON logger `cpi_matrix` logs `ts`, `level`, `logger`, `msg`, `method`, `path` (query string stripped), `status_code`, `duration_ms`. Sentry Developer free tier verified (5k errors/mo, 30 d retention) but SDK deferred to avoid extra dep/DSN secret.

---

## Narrative Log (verifiable facts for pitch & statements)

- **2026-11-05:** Same zone dataset produces 4 distinct rankings by business model (`test_business_type_changes_ranking`); PDF works offline via tested fallback; public-key exposure on `leads` found and closed same day via RLS + revoke.
- **2026-11-07:** CI live with pinned `requirements-dev.txt`, `ruff`, `mypy`, and 26 passing unit tests.
- **2026-11-08:** Free-tier LLM autorouting live (`Gemini -> Groq -> OpenRouter -> template`).
- **2026-11-10:** PDF/AI offloaded to worker thread (thread-ID test); bot gained `/start` fallback, 300 s timeout, 30 s+retry HTTP calls, clean shutdown (no duplicate polling).
- **2026-11-11:** Leads deduplicated with `UNIQUE(telegram_user_id)` upsert; open `POST /leads` removed; CORS `allow_credentials=False`.
- **2026-11-15:** Multi-city migration (`cities`, `zones`, `zone_metrics`) + GDPR consent/contact_consent/retention migrations applied in prod.
- **2026-11-29:** 33 tests passing, 65% real coverage (up from 55%), `mypy` expanded to 9 modules, unused GeoJSON removed, `ZoneOut` response model wired.
- **2026-12-10:** `copenhagen_stats.py` automated KKBEF1, KKIND3, FOLK1A, INDKP101, WFS `k101:bydel`, and Overpass OSM for all 11 districts; validated offline (D-030) and audited docs (D-031); confirmed no free real-estate API (D-029); hardened RLS on Phase 3 tables (D-033); shipped TTL cache (D-032), `X-API-Key` auth (D-034), `slowapi` rate limiting (D-035), and PII-free JSON logging (D-036).
- **2026-12-19:** Codebase audit surfaced post-Phase-3 regressions (`business_type` & `X-API-Key` missing in clients, `population_gen_z` `int` vs `%` float mismatch, bot error/consent gaps, duplicate FastAPI decorators, repo clutter) — scheduled as Phase 1.5 before new features.
