# TODO - Copenhagen Re-Commerce Matrix

Single source of truth for bugs, architecture, product, DevOps, and GTM. Companion: `DECISIONS.md`.
**Hard rules:** budget zero | no real secrets anywhere | no invented numbers or claims | verify before claiming (`VERIFY`).
Legend: `[ ]` todo, `[~]` partial, `[x]` done, `[!]` broken/regression found in 2026-12-19 audit.

---

## Execution Focus (Now -> Next -> Later)

- **Now (Stabilize, ~1 session):** Fix audit regressions `1.24`–`1.29` (clients sending `business_type` + `X-API-Key`, `population_gen_z` float/`%` alignment, bot gaps, duplicate decorators).
- **Next (Data Moat, 2–3 sessions):** `3.11` connect pipeline -> `zone_metrics` -> API (starts real time series `3.06`), `3.12` scraper drift checks, `3.14` differentiate `upcycling` vs `curated_vintage` (Spearman 0.99).
- **Then (Demo & Traction):** `4.06` + `4.16` pillar breakdown/explainability + `4.08` dashboard PDF export, `6.02` 5–10 Copenhagen shop interviews, `3.16` second pilot city.

## Current Reality Snapshot

| Area | State | Reality Check |
|---|---|---|
| CPI Engine & Profiles | `[x]` | 4 profiles in `cpi_engine.py`; weights unvalidated (`3.09`); `upcycling` ≈ `curated_vintage` (`3.14`) |
| Official Data Pipeline | `[x]` | `copenhagen_stats.py` automates all 11 districts (KKBEF1, KKIND3, FOLK1A, INDKP101, WFS, OSM) |
| Multi-city DB & History | `[~]` | Tables exist with RLS (`3.01`, D-033), but API still reads `copenhagen_zones`; `zone_metrics` empty (`3.11`) |
| Dashboard | `[!]` | PyDeck 3D + theme work; **ignores sidebar `business_type`**, no `X-API-Key`, formats `%` as residents |
| Telegram Bot | `[!]` | Lead funnel + consent + PDF work; missing `X-API-Key`, silent RPC failures, `contact_consent` unused |
| API Security & Ops | `[x]` | `X-API-Key`, `slowapi`, TTL cache, PII-free JSON logs live (duplicate decorators in `main.py`, `1.29`) |
| GDPR | `[~]` | Consent, audit, `/delete_my_data`, 12-mo anonymisation in prod; `contact_consent` UI + email path pending |
| Commercial Real Estate | `[x]` | Checked (D-029): no zero-cost API; use free OSM proxies instead (`3.15`) |
| Tests & CI | `[~]` | `ruff`/`mypy`/`pytest` pass (last recorded: 43 tests); CI runs checks twice (`5.10`); no client contract tests (`5.09`) |

---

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
- [~] **1.15** Docker `.env` risk — N/A (Dockerfile/compose intentionally empty, no image distributed).
- [x] **1.16** RLS ON + `anon`/`authenticated` revoked on all 6 public tables (`eu-west-1`, D-033). **VERIFY** Render env key role.
- [x] **1.17** Removed unused open `POST /leads`.
- [x] **1.18** CORS `allow_credentials=False`.
- [x] **1.19** No PII/secrets in `database.py`/`bot.py` logs.
- [x] **1.20** Basic git history secret scan (`git log --all -p`); no real secrets found (no Docker/gitleaks).
- [x] **1.21** Pinned runtime deps in `requirements.txt` (removed unused `plotly`).
- [~] **1.22** `scripts/keep_alive.py` built (Render `/zones` ping); external cron setup pending.
- [x] **1.23** Verified Streamlit Cloud sleeps after 12 h inactivity (manual wake; no official keep-alive).

---

## Phase 1.5 - Audit Regressions & Repo Hygiene (DO FIRST)

Done when: changing profile in dashboard/bot updates real data with `X-API-Key`, `%` Gen Z share is typed and displayed accurately end-to-end, bot handles all errors honestly, and root clutter is gone.

- [ ] **1.24** `population_gen_z` type mismatch (`INTEGER` vs `%` float): migrate DB column to `NUMERIC` (or add `share_18_35_pct`), change `schemas.py` `ZoneBase.population_gen_z` to `float`, and remove `int(...)` truncation in `seed_data.py` `POPULATION_MIN`/`POPULATION_MAX`. (Additive SQL + explicit approval required per DB rules.)
- [ ] **1.25** Fix `dashboard.py` profile selector regression: pass `params={"business_type": active_profile_key}` into `fetch_raw_zones(business_type)` so cache key and API call reflect the sidebar choice.
- [ ] **1.26** Send `X-API-Key` header from both `dashboard.py` and `bot.py` (`_fetch_with_retry`), read from `API_KEY` env var (breaks with `401` once `5.01` is enabled on Render).
- [ ] **1.27** Update `population_gen_z` labels/formatting from `"{:,.0f} residenti"` to `"{:.1f}%"` / `"Quota 18-35 (%)"` across `dashboard.py`, `bot.py`, `pdf_generator.py`, and `ai_reporter.py` (prompt + `_fallback_narrative`).
- [ ] **1.28** Fix `bot.py` defects:
  - Move misplaced `else:` in `receive_email()` so non-200 API responses actually notify the user.
  - Abort/warn honestly instead of saying `"Dati registrati con successo!"` if `supabase is None` or `insert_lead_with_consent` fails.
  - Prompt for & store `contact_consent` (optional separate opt-in for `2.02`).
  - Add `parse_mode="HTML"` to `reply_text` calls in `delete_my_data()`.
  - Pass `business_type` in `list_zones()` instead of hardcoding `:curated_vintage`.
  - Keep standalone `python bot.py` running (block on stop signal) or document API-only entrypoint.
- [ ] **1.29** Code cleanup: remove duplicate `@app.get("/zones")` and `@app.get("/zones/top")` decorators and guard `supabase is None` in `main.py`; remove residual `cpi_score` fallback in `pdf_generator.py`; drop unused `DEFAULT_MODEL` in `ai_reporter.py`.
- [ ] **1.30** Clean root clutter: delete or archive untracked `debug_*.py`, `tmp_*.py`, and duplicate root CSV/GeoJSON files (keep canonical inputs in `data/input/`). Review & commit or revert uncommitted changes in `scripts/fetch_demographics.py`.
- [ ] **1.31** Re-verify `README.md`, `docs/core_strategy.md`, and `scripts/model_validation.py`: fix contradictory KKIND3 income sentence in `docs/core_strategy.md`, update `README.md` `mypy` command (9 modules), and update `model_validation.py` stale "hand-assigned" banner after re-running on real data.

---

## Phase 2 - Honesty, GDPR & Quality

- [~] **2.01** Privacy notice (`PRIVACY.md`) shown before collection. **VERIFY** controller contact details with Rob.
- [x] **2.02** DB columns `consent_version`, `consent_at`, `privacy_notice_url`, `contact_consent`, `contact_consent_at` migrated to prod (2026-11-15). Bot UI wiring in `1.28`.
- [~] **2.03** `/delete_my_data` + `DELETE /leads/{telegram_user_id}` with audit live; email erasure path + future related tables pending.
- [~] **2.04** 12-month anonymisation RPC + monthly GitHub Actions workflow applied in prod (2026-11-15).
- [~] **2.05** Data minimisation review: **VERIFY** whether `telegram_username` is needed. (Region confirmed: `eu-west-1`.)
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
- [~] **2.17** Cline LiteLLM setup abandoned due to free-tier quota blocks.
- [x] **2.18** Project LLM autorouting implemented (`autorouting.py`, D-015).

---

## Phase 3 - Data Foundation & Model Moat (Core Startup Advantage)

Done when: every monthly run writes dated snapshots to `zone_metrics`, the API reads the normalized multi-city schema, and the CPI model is empirically grounded and defensible across cities.

- [x] **3.01** Multi-city schema deployed (`cities`, `zones`, `zone_metrics`, D-013, D-033).
- [x] **3.02** Written formulas for Supply, Demographics, Market Gap (`docs/core_strategy.md`, D-020).
- [x] **3.03** Automated demographics & income for all 11 districts (`KKBEF1`, `KKIND3`, `FOLK1A`, `INDKP101`, D-022..D-026).
- [x] **3.04 Market Gap from OpenStreetMap (Overpass).** Automated WFS/OSM join for `shop=second_hand|charity` per 1k inh. (inverse min-max, D-027).
- [x] **3.05 Supply data.** Automated WFS/OSM join for `recycling:clothes|textiles=yes` per 1k inh. (min-max, D-027).
- [ ] **3.06 Time series snapshots.** Monthly run writes dated rows to `zone_metrics`; add trend delta view (6+ months needed before claiming trends).
- [ ] **3.07 Saturation index.** Compute 6-month delta of second-hand shop counts from `zone_metrics` (frame as "change since last snapshot", never real-time).
- [x] **3.08** Offline validation script (`scripts/model_validation.py`, D-030) + smoke test. Re-run on fresh automated data (`1.31`).
- [~] **3.09** Profile weight justification: product rationale written (D-028); **still needs interviews / desk research** (`6.02`).
- [x] **3.10** Commercial real estate check: no zero-cost API (Ejendomstorvet/Lokaleportalen paid, D-029). No invented rent numbers.
- [ ] **3.11 Unify pipeline -> DB -> API.** Have `copenhagen_stats.py` upsert `zones` + `zone_metrics` (not just rewrite `seed_data.py`), and switch `main.py` to read from `zones`/`zone_metrics` with `city` filter. Deprecate `copenhagen_zones` only after parity tests pass.
- [ ] **3.12 Data quality & scraper drift checks.** Fail loudly / alert in GitHub Actions if KKBEF1/KKIND3 ASP selectors break, districts < 11, Overpass returns 0 POIs, or values shift >30% month-over-month. Commit OSM/WFS snapshots in `update-demographics.yml` too.
- [ ] **3.13 Cross-city normalization strategy.** Min-max on 11 districts is outlier-sensitive and breaks city-to-city comparison. Evaluate percentile ranks, z-scores, or national reference bands before adding city #2.
- [ ] **3.14 Differentiate `upcycling` vs `curated_vintage`.** D-030 found Spearman 0.99 between them. Add a distinguishing feature (e.g. OSM textile/fabric/tailor/repair POIs) or merge/re-weight profiles based on `6.02`.
- [ ] **3.15 Free OSM location proxies (real-estate substitute).** Add zero-cost layers via Overpass: Metro/S-tog station density, university/student housing proximity, pedestrian streets, café density (youth footfall proxy). Keep separate from CPI until validated.
- [ ] **3.16 Second pilot city (e.g. Aarhus or Odense).** Prove multi-city architecture works by adding rows + config only (no code forks). Uses StatBank national tables + OSM.

---

## Phase 4 - High-Impact Product Features

Focus on demo/B2B-conversion wins first; defer auth/white-label/payments until real users pull for them.

### Dashboard (priority for demos)
- [ ] **4.06 Two-district benchmark + pillar breakdown / radar chart** (Executive styling: 16 px radius, `#6E8E80`, light/dark).
- [ ] **4.08 Direct PDF download button** in dashboard (reuse `pdf_generator.py`).
- [ ] **4.16 Explainability, freshness & attribution.** Add "Why this district ranks #1" pillar contribution bar, data snapshot date badge (e.g. `2026Q4`), and mandatory OSM ODbL + Statistics Denmark CC-BY 4.0 attribution in dashboard, bot, and PDF footer.
- [ ] **4.07 Map quality:** per-profile normalized color scale, elevation baseline label, optional OSM competitor/recycling pins layer.
- [ ] **4.09 Responsive QA** at iPad width (~1024 px).
- [ ] **4.10 Auth & saved scenarios** (`Supabase Auth` free tier, **VERIFY** current MAU limit) + per-user RLS — only when real users ask.
- [ ] **4.11 Enterprise branding** — only with paying customer.

### Telegram Bot
- [ ] **4.01 Functional onboarding quiz** (model, budget, floor area) — only build once inputs measurably change ranking/filtering.
- [ ] **4.02 Favorites `/salva`** (2–3 districts) stored in `favorites` table, covered by `/delete_my_data`.
- [ ] **4.03 Natural-language query -> structured JSON filter** via `autorouting.py` (LLM translates intent only; CPI engine does math; fallback to menu).
- [ ] **4.04 Proactive snapshot alerts** (opt-in + `/stop`, only after `3.07`/`3.11`).
- [ ] **4.05 In-chat payments** — deferred (see re-evaluated table).

### Reports
- [ ] **4.12 Multi-page PDF redesign** with cover + open-licence TTF font (**VERIFY** licence).
- [ ] **4.13 Embedded charts in PDF** (matplotlib PNG: radar + pillar bars).
- [ ] **4.14 PPTX export** (`python-pptx`) after PDF v2 stabilizes.
- [ ] **4.15 White-label & monthly recap email** — only after auth, customer pull, double opt-in, free email quota check.

---

## Phase 5 - Platform, QA & DevOps

- [x] **5.01** Shared `X-API-Key` guard (`hmac.compare_digest`, D-034). Client wiring in `1.26`.
- [x] **5.02** Rate limiting with `slowapi` (30/min read, 5/min delete, D-035).
- [x] **5.03** In-process 60 s `TTLCache` on `GET /zones` (D-032).
- [x] **5.04** PII-free JSON structured logging (D-036); Sentry SDK deferred.
- [ ] **5.05 CD & post-deploy check.** Ensure Render deploys only after green CI (**VERIFY** setting) + hit `/` health check.
- [ ] **5.06 Automated DB backups.** **VERIFY** Supabase free-tier backup policy; if none, add encrypted scheduled `pg_dump` via GitHub Actions honoring 12-mo retention (`2.04`).
- [ ] **5.07 Docker cleanup** (only if Docker is re-enabled later).
- [ ] **5.08 Split batch dependencies.** Move `playwright` and `shapely` into `requirements-batch.txt` so Render/Streamlit stay lean and fast to build.
- [ ] **5.09 Contract tests (API <-> dashboard <-> bot).** Test `ZoneOut` schema against real `seed_data.py` shapes, `business_type` forwarding, `X-API-Key` header, and non-200 handling.
- [ ] **5.10 Deduplicate CI + type `main.py`/`bot.py`.** Remove duplicate `ruff`/`mypy` calls in `ci.yml`; extend `mypy` to all source modules.

---

## Phase 6 - Traction, Business & Competitions (Run in Parallel)

- [ ] **6.01 Competitor & Blue Ocean research.** Verify CARTO, Placer.ai, Nordic GIS players; build fact-backed ERRC grid in `docs/core_strategy.md`.
- [ ] **6.02 Customer discovery (highest business ROI).** Run 5–10 short interviews with Copenhagen vintage shops, kilo-sale organizers, and pop-up founders. Log pain points, willingness-to-pay, and feedback on CPI weights (`3.09`).
- [ ] **6.03 Pricing hypothesis.** Keep $49 / $299 strictly labelled as hypotheses until `6.02` validates them.
- [ ] **6.04 Free static landing page** (e.g. GitHub Pages) with interactive screenshots + GDPR-compliant waitlist.
- [ ] **6.05 Freemium tiers** — only after `1.26`, `2.01`–`2.03`, and real demand.
- [ ] **6.06 API-as-a-service** — only after checking OSM ODbL + Statistics Denmark licences and securing a pilot buyer.
- [x] **6.07 Pitch claims audit** (`scripts/pitch_claims_audit.py`, D-031). Re-run after any README/strategy/CPI edit.
- [ ] **6.08 Honest AI framing (IASC/CBS/ITU).** Pitch as "deterministic, open-data CPI + zero-PII LLM strategic narration" (add `4.03` NL search if pursuing stronger AI angle).
- [ ] **6.09 Narrative log maintenance.** Append one verifiable line to `DECISIONS.md` after every milestone.
- [ ] **6.10 Competition rules & deadlines.** Record official rubrics/dates when available.
- [ ] **6.11 Pilot design-partner offer.** Recruit 1–2 Copenhagen re-commerce operators to test a real site-selection decision and publish an anonymized case study (real traction > hypothetical TAM).

---

## Re-Evaluated / Intentionally Deferred (Budget Zero)

| Idea | Decision | Why |
|---|---|---|
| Redis cache | Use in-process `TTLCache` | ~11 rows; zero extra ops/cost |
| JWT auth | Use shared `X-API-Key` | Only dashboard + bot call API; JWT when users log in (`4.10`) |
| Mapbox | Stay on PyDeck + CARTO | Free, zero lock-in, fits browser theme |
| Stripe / Telegram payments | Defer | Legal/tax entity, fee overhead, unvalidated price |
| Next.js rewrite | Defer | Streamlit suffices for demos/pilots; revisit with paying users |
| Live Overpass calls | Monthly batch | Fair use, speed, builds time-series moat |
| OpenAI / paid LLMs | Free-tier autorouting (`D-015`) | Budget zero |
| Custom domain | Defer | Costs money |
| Real-time competitor alerts | Snapshot diffs | OSM is not real-time |
| Ejendomstorvet API | Excluded (`D-029`) | Paid / no redistribution |

## Verify Before Claiming

- Render API key role (must be server-side secret, never public) & auto-deploy-after-CI setting.
- Controller contact info in `PRIVACY.md` and necessity of storing `telegram_username`.
- Supabase free-tier backup policy & current inactivity pause window.
- Current free-tier quotas for Gemini (`gemini-3.8-flash`), Groq, OpenRouter, and Streamlit Cloud sleep policy.
- Commercial redistribution terms of OSM ODbL + Statistics Denmark CC-BY 4.0 before any API-as-a-service (`6.06`).
- Competitor pricing/positioning and competition rules/deadlines (`6.01`, `6.10`).
