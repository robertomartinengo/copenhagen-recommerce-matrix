# TODO Archive (Completed `[x]` Tasks)

Verbatim completed tasks moved from `TODO.md` on 2026-12-19 to keep `TODO.md` compact for agent sessions.

## Phase 1 - Foundation Fixes & Security (Complete)

- [x] **1.01** CI green with pinned `requirements-dev.txt`, `ruff`, `mypy`. (2026-11-07)
- [x] **1.02** Removed circular `cpi_score` fallback in `calculate_dynamic_cpi`; added `demographics_score` (D-016).
- [x] **1.03** Removed double CPI computation from `dashboard.py` (D-017; see regression `1.25`).
- [x] **1.04** Rewrote `seed_data.py` with idempotent upsert on `district_code` + `--reset` flag.
- [x] **1.05** Safe PDF filenames (`_sanitize_filename`) + unique `NamedTemporaryFile`.
- [x] **1.06** Offloaded PDF/AI generation to `asyncio.to_thread` (verified with thread-ID test).
- [x] **1.07** Telegram HTML parse mode with `_md_to_html()` escaping.
- [x] **1.08** Error instead of `zones[0]` fallback when district missing in PDF flow.
- [x] **1.09** Non-200 API branches return errors (`calc_top`, `list_zones`; PDF flow regressed -> `1.28`).
- [x] **1.10** `/start` fallback + `conversation_timeout=300` + `build_conv_handler()`.
- [x] **1.11** `httpx` timeout 30 s + 1 retry (`_fetch_with_retry`) for Render cold starts.
- [x] **1.12** Single bot polling lifecycle via `_bot_task` + `stop_telegram_bot()`.
- [x] **1.13** Lead deduplication + `UNIQUE(telegram_user_id)` upsert migration.
- [x] **1.14** Gemini default set to `gemini-3.8-flash` (env `GEMINI_MODEL`); provider failures logged via `logging` (D-006, D-015).
- [x] **1.16** RLS ON + `anon`/`authenticated` revoked on all 6 public tables (`eu-west-1`, D-033). **VERIFY** Render env key role.
- [x] **1.17** Removed unused open `POST /leads`.
- [x] **1.18** CORS `allow_credentials=False`.
- [x] **1.19** No PII/secrets in `database.py`/`bot.py` logs.
- [x] **1.20** Basic git history secret scan (`git log --all -p`); no real secrets found (no Docker/gitleaks).
- [x] **1.21** Pinned runtime deps in `requirements.txt` (removed unused `plotly`).
- [x] **1.23** Verified Streamlit Cloud sleeps after 12 h inactivity (manual wake; no official keep-alive).

## Phase 2 - Honesty, GDPR & Quality

- [x] **2.02** DB columns `consent_version`, `consent_at`, `privacy_notice_url`, `contact_consent`, `contact_consent_at` migrated to prod (2026-11-15). Bot UI wiring in `1.28`.
- [x] **2.06** No PII in LLM prompts (D-006, D-018, D-019).
- [x] **2.07** Removed false README claims (choropleth, radar, Plotly, Premium tier, 100% coverage).
- [x] **2.08** Aligned CPI weights (4 profiles) and 0-10 scale across docs.
- [x] **2.09** Documented provenance in `seed_data.py` (now automated sources, D-022..D-027).
- [x] **2.10** Licence wording aligned to Proprietary (D-011).
- [x] **2.11** DB coords take priority over `COPENHAGEN_COORDS` fallback in `dashboard.py`; map theme matches D-008.
- [x] **2.12** `.env.example` aligned (`GEMINI_MODEL`, `API_URL=http://127.0.0.1:8000`).
- [x] **2.13** PDF footer honestly labels `llm` vs `template`, real page count, no "high ROI" claim.
- [x] **2.14** Wired `schemas.ZoneOut` as `response_model` on `GET /zones`; removed unused `copenhagen_districts.geojson`.
- [x] **2.15** Mocked Gemini in `test_pdf_generator.py`; added bot handler tests (33 tests, 65% real coverage at 2026-11-29).
- [x] **2.16** Added `ruff` + 9-module `mypy` in CI (`bot.py` & `main.py` excluded pending typing cleanup).
- [x] **2.18** Project LLM autorouting implemented (`autorouting.py`, D-015).

## Phase 3 - Data Foundation & Model Moat (Core Startup Advantage)

- [x] **3.01** Multi-city schema deployed (`cities`, `zones`, `zone_metrics`, D-013, D-033).
- [x] **3.02** Written formulas for Supply, Demographics, Market Gap (`docs/core_strategy.md`, D-020).
- [x] **3.03** Automated demographics & income for all 11 districts (`KKBEF1`, `KKIND3`, `FOLK1A`, `INDKP101`, D-022..D-026).
- [x] **3.04 Market Gap from OpenStreetMap (Overpass).** Automated WFS/OSM join for `shop=second_hand|charity` per 1k inh. (inverse min-max, D-027).
- [x] **3.05 Supply data.** Automated WFS/OSM join for `recycling:clothes|textiles=yes` per 1k inh. (min-max, D-027).
- [x] **3.08** Offline validation script (`scripts/model_validation.py`, D-030) + smoke test. Re-run on fresh automated data (`1.31`).
- [x] **3.10** Commercial real estate check: no zero-cost API (Ejendomstorvet/Lokaleportalen paid, D-029). No invented rent numbers.

## Phase 5 - Platform, QA & DevOps

- [x] **5.01** Shared `X-API-Key` guard (`hmac.compare_digest`, D-034). Client wiring in `1.26`.
- [x] **5.02** Rate limiting with `slowapi` (30/min read, 5/min delete, D-035).
- [x] **5.03** In-process 60 s `TTLCache` on `GET /zones` (D-032).
- [x] **5.04** PII-free JSON structured logging (D-036); Sentry SDK deferred.

## Phase 6 - Traction, Business & Competitions (Run in Parallel)

- [x] **6.07 Pitch claims audit** (`scripts/pitch_claims_audit.py`, D-031). Re-run after any README/strategy/CPI edit.
