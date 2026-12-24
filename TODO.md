# TODO - Copenhagen Re-Commerce Matrix

> **Status: FROZEN / PAUSED — 2026-12-24.** Active development is stopped because the current business model did not support a sustainable recurring service, and key data and methodology assumptions need reconsideration. All open and partial items below are frozen. See the [project retrospective](docs/PROJECT_RETROSPECTIVE.md).

Single source of truth for bugs, architecture, product, DevOps, and GTM. Companion: `DECISIONS.md`.
**Hard rules:** budget zero | no real secrets anywhere | no invented numbers or claims | verify before claiming (`VERIFY`).
Legend: `[ ]` todo, `[~]` partial, `[x]` done, `[!]` broken/regression found in 2026-12-19 audit.
Open Tasks Index lists only open/partial/blocked items; completed `[x]` tasks are removed from the index and kept `[x]` in details.

---

## Open Tasks Index

| ID | Short title | Likely files | Difficulty | Lines |
|---|---|---|---|---|
| `1.15` (~) | Docker  | `Dockerfile` | BASSA | L95 |
| `1.24` ( ) | population_gen_z type mismatch (INTEGER... | `schemas.py, seed_data.py, supabase/` | MEDIA | L106 |
| `1.27` ( ) | Update population_gen_z labels/formatti... | `dashboard.py, bot.py, pdf_generator.py, ai_reporter.py` | MEDIA | L109 |
| `1.28` ( ) | Fix bot | `bot.py` | MEDIA | L110-L116 |
| `1.29` ( ) | Code cleanup | `main.py, pdf_generator.py, ai_reporter.py` | BASSA | L117 |
| `1.31` ( ) | Re-verify README | `README.md, docs/core_strategy.md, scripts/model_validation.py` | BASSA | L119 |
| `2.01` (~) | Privacy notice (PRIVACY | `PRIVACY.md` | BASSA | L125 |
| `2.03` (~) | /delete_my_data + DELETE /leads/{telegr... | `bot.py, main.py, PRIVACY.md` | MEDIA | L126 |
| `2.04` (~) | 12-month anonymisation RPC + monthly Gi... | `scripts/anonymize_leads.py, .github/workflows/` | BASSA | L127 |
| `2.05` (~) | Data minimisation review | `PRIVACY.md, supabase/schema.sql` | BASSA | L128 |
| `2.17` (~) | Cline LiteLLM setup abandoned due to fr... | `—` | BASSA | L129 |
| `3.06` ( ) | Time series snapshots | `copenhagen_stats.py, supabase/` | ALTA | L139 |
| `3.07` ( ) | Saturation index | `copenhagen_stats.py, cpi_engine.py` | MEDIA | L140 |
| `3.09` (~) | Profile weight justification | `DECISIONS.md, cpi_engine.py` | MEDIA | L141 |
| `3.11` ( ) | Unify pipeline -> DB -> API | `copenhagen_stats.py, main.py, supabase/` | ALTA | L142 |
| `3.12` ( ) | Data quality & scraper drift checks | `copenhagen_stats.py, .github/workflows/` | MEDIA | L143 |
| `3.13` ( ) | Cross-city normalization strategy | `cpi_engine.py, docs/core_strategy.md` | MEDIA | L144 |
| `3.14` ( ) | Differentiate upcycling vs curated_vintage | `cpi_engine.py, copenhagen_stats.py` | MEDIA | L145 |
| `3.15` ( ) | Free OSM location proxies (real-estate ... | `copenhagen_stats.py` | MEDIA | L146 |
| `3.16` ( ) | Second pilot city (e | `copenhagen_stats.py, supabase/` | ALTA | L147 |
| `4.06` ( ) | Two-district benchmark + pillar breakdo... | `dashboard.py` | MEDIA | L158 |
| `4.08` ( ) | Direct PDF download button | `dashboard.py, pdf_generator.py` | BASSA | L159 |
| `4.16` ( ) | Explainability, freshness & attribution | `dashboard.py, bot.py, pdf_generator.py` | MEDIA | L160 |
| `4.07` ( ) | Map quality | `dashboard.py` | MEDIA | L161 |
| `4.09` ( ) | Responsive QA | `dashboard.py` | BASSA | L162 |
| `4.10` ( ) | Auth & saved scenarios | `dashboard.py, supabase/` | ALTA | L163 |
| `4.11` ( ) | Enterprise branding | `dashboard.py` | MEDIA | L164 |
| `4.01` ( ) | Functional onboarding quiz | `bot.py` | MEDIA | L167 |
| `4.02` ( ) | Favorites /salva | `bot.py, supabase/` | MEDIA | L168 |
| `4.03` ( ) | Natural-language query -> structured JS... | `bot.py, autorouting.py` | ALTA | L169 |
| `4.04` ( ) | Proactive snapshot alerts | `bot.py, copenhagen_stats.py` | ALTA | L170 |
| `4.05` ( ) | In-chat payments | `—` | ALTA | L171 |
| `4.12` ( ) | Multi-page PDF redesign | `pdf_generator.py` | MEDIA | L174 |
| `4.13` ( ) | Embedded charts in PDF | `pdf_generator.py` | MEDIA | L175 |
| `4.14` ( ) | PPTX export | `pdf_generator.py` | MEDIA | L176 |
| `4.15` ( ) | White-label & monthly recap email | `pdf_generator.py, supabase/` | ALTA | L177 |
| `5.05` ( ) | CD & post-deploy check | `.github/workflows/ci.yml, Render` | BASSA | L183 |
| `5.06` ( ) | Automated DB backups | `.github/workflows/, supabase/` | MEDIA | L184 |
| `5.07` ( ) | Docker cleanup | `Dockerfile, docker-compose.yml` | BASSA | L185 |
| `5.08` ( ) | Split batch dependencies | `requirements.txt, requirements-batch.txt` | BASSA | L186 |
| `5.09` ( ) | Contract tests (API <-> dashboard <-> bot) | `test_main.py, test_bot.py` | MEDIA | L187 |
| `5.10` ( ) | Deduplicate CI + type main | `.github/workflows/ci.yml, main.py, bot.py` | MEDIA | L188 |
| `6.01` ( ) | Competitor & Blue Ocean research | `docs/core_strategy.md` | BASSA | L196 |
| `6.02` ( ) | Customer discovery (highest business ROI) | `DECISIONS.md` | MEDIA | L197 |
| `6.03` ( ) | Pricing hypothesis | `docs/core_strategy.md` | BASSA | L198 |
| `6.04` ( ) | Free static landing page | `docs/` | MEDIA | L199 |
| `6.05` ( ) | Freemium tiers | `main.py, bot.py, dashboard.py` | ALTA | L200 |
| `6.06` ( ) | API-as-a-service | `main.py, PRIVACY.md` | ALTA | L201 |
| `6.08` ( ) | Honest AI framing | `docs/core_strategy.md` | BASSA | L202 |
| `6.09` ( ) | Narrative log maintenance | `DECISIONS.md` | BASSA | L203 |
| `6.10` ( ) | Competition rules & deadlines | `docs/` | BASSA | L204 |
| `6.11` ( ) | Pilot design-partner offer | `docs/, DECISIONS.md` | MEDIA | L205 |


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

- [~] **1.15** Docker `.env` risk — N/A (Dockerfile/compose intentionally empty, no image distributed).
- [x] **1.22** `scripts/keep_alive.py` + GitHub Actions schedule configured with `API_URL`; allow up to 120 seconds for Render free-instance wake-up.

---

- *(21 completed `[x]` task(s) archived verbatim in `docs/TODO_ARCHIVE.md`.)*

## Phase 1.5 - Audit Regressions & Repo Hygiene (DO FIRST)

Done when: changing profile in dashboard/bot updates real data with `X-API-Key`, `%` Gen Z share is typed and displayed accurately end-to-end, bot handles all errors honestly, and root clutter is gone.

- [ ] **1.24** `population_gen_z` type mismatch (`INTEGER` vs `%` float): migrate DB column to `NUMERIC` (or add `share_18_35_pct`), change `schemas.py` `ZoneBase.population_gen_z` to `float`, and remove `int(...)` truncation in `seed_data.py` `POPULATION_MIN`/`POPULATION_MAX`. (Additive SQL + explicit approval required per DB rules.)
- [x] **1.25** Fix `dashboard.py` profile selector regression: pass `params={"business_type": active_profile_key}` into `fetch_raw_zones(business_type)` so cache key and API call reflect the sidebar choice.
- [x] **1.26** Send `X-API-Key` header from both `dashboard.py` and `bot.py` (`_fetch_with_retry`), read from `API_KEY` env var (breaks with `401` once `5.01` is enabled on Render).
- [ ] **1.27** Update `population_gen_z` labels/formatting from `"{:,.0f} residenti"` to `"{:.1f}%"` / `"Quota 18-35 (%)"` across `dashboard.py`, `bot.py`, `pdf_generator.py`, and `ai_reporter.py` (prompt + `_fallback_narrative`).
- [ ] **1.28** Fix `bot.py` defects:
  - Move misplaced `else:` in `receive_email()` so non-200 API responses actually notify the user.
  - Abort/warn honestly instead of saying `"Dati registrati con successo!"` if `supabase is None` or `insert_lead_with_consent` fails.
  - Prompt for & store `contact_consent` (optional separate opt-in for `2.02`).
  - Add `parse_mode="HTML"` to `reply_text` calls in `delete_my_data()`.
  - Pass `business_type` in `list_zones()` instead of hardcoding `:curated_vintage`.
  - Keep standalone `python bot.py` running (block on stop signal) or document API-only entrypoint.
- [ ] **1.29** Code cleanup: remove duplicate `@app.get("/zones")` and `@app.get("/zones/top")` decorators and guard `supabase is None` in `main.py`; remove residual `cpi_score` fallback in `pdf_generator.py`; drop unused `DEFAULT_MODEL` in `ai_reporter.py`.
- [x] **1.30** Clean root clutter: delete or archive untracked `debug_*.py`, `tmp_*.py`, and duplicate root CSV/GeoJSON files (keep canonical inputs in `data/input/`). Review & commit or revert uncommitted changes in `scripts/fetch_demographics.py`. Verified: no matching files in the root, scratch files are already in `_scratch_archive/`, canonical CSV/GeoJSON files remain in `data/input/`, and the wrapper has no uncommitted changes.
- [ ] **1.31** Re-verify `README.md`, `docs/core_strategy.md`, and `scripts/model_validation.py`: fix contradictory KKIND3 income sentence in `docs/core_strategy.md`, update `README.md` `mypy` command (9 modules), and update `model_validation.py` stale "hand-assigned" banner after re-running on real data.

---

## Phase 2 - Honesty, GDPR & Quality

- [~] **2.01** Privacy notice (`PRIVACY.md`) shown before collection. **VERIFY** controller contact details with Rob.
- [~] **2.03** `/delete_my_data` + `DELETE /leads/{telegram_user_id}` with audit live; email erasure path + future related tables pending.
- [~] **2.04** 12-month anonymisation RPC + monthly GitHub Actions workflow applied in prod (2026-11-15).
- [~] **2.05** Data minimisation review: **VERIFY** whether `telegram_username` is needed. (Region confirmed: `eu-west-1`.)
- [~] **2.17** Cline LiteLLM setup abandoned due to free-tier quota blocks.

---

- *(13 completed `[x]` task(s) archived verbatim in `docs/TODO_ARCHIVE.md`.)*

## Phase 3 - Data Foundation & Model Moat (Core Startup Advantage)

Done when: every monthly run writes dated snapshots to `zone_metrics`, the API reads the normalized multi-city schema, and the CPI model is empirically grounded and defensible across cities.

- [ ] **3.06 Time series snapshots.** Monthly run writes dated rows to `zone_metrics`; add trend delta view (6+ months needed before claiming trends).
- [ ] **3.07 Saturation index.** Compute 6-month delta of second-hand shop counts from `zone_metrics` (frame as "change since last snapshot", never real-time).
- [~] **3.09** Profile weight justification: product rationale written (D-028); **still needs interviews / desk research** (`6.02`).
- [ ] **3.11 Unify pipeline -> DB -> API.** Have `copenhagen_stats.py` upsert `zones` + `zone_metrics` (not just rewrite `seed_data.py`), and switch `main.py` to read from `zones`/`zone_metrics` with `city` filter. Deprecate `copenhagen_zones` only after parity tests pass.
- [ ] **3.12 Data quality & scraper drift checks.** Fail loudly / alert in GitHub Actions if KKBEF1/KKIND3 ASP selectors break, districts < 11, Overpass returns 0 POIs, or values shift >30% month-over-month. Commit OSM/WFS snapshots in `update-demographics.yml` too.
- [ ] **3.13 Cross-city normalization strategy.** Min-max on 11 districts is outlier-sensitive and breaks city-to-city comparison. Evaluate percentile ranks, z-scores, or national reference bands before adding city #2.
- [ ] **3.14 Differentiate `upcycling` vs `curated_vintage`.** D-030 found Spearman 0.99 between them. Add a distinguishing feature (e.g. OSM textile/fabric/tailor/repair POIs) or merge/re-weight profiles based on `6.02`.
- [ ] **3.15 Free OSM location proxies (real-estate substitute).** Add zero-cost layers via Overpass: Metro/S-tog station density, student housing proximity, pedestrian streets, café density (youth footfall proxy). Keep separate from CPI until validated.
- [ ] **3.16 Second pilot city (e.g. Aarhus or Odense).** Prove multi-city architecture works by adding rows + config only (no code forks). Uses StatBank national tables + OSM.

---

- *(7 completed `[x]` task(s) archived verbatim in `docs/TODO_ARCHIVE.md`.)*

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

- [ ] **5.05 CD & post-deploy check.** Ensure Render deploys only after green CI (**VERIFY** setting) + hit `/` health check.
- [ ] **5.06 Automated DB backups.** **VERIFY** Supabase free-tier backup policy; if none, add encrypted scheduled `pg_dump` via GitHub Actions honoring 12-mo retention (`2.04`).
- [ ] **5.07 Docker cleanup** (only if Docker is re-enabled later).
- [ ] **5.08 Split batch dependencies.** Move `playwright` and `shapely` into `requirements-batch.txt` so Render/Streamlit stay lean and fast to build.
- [ ] **5.09 Contract tests (API <-> dashboard <-> bot).** Test `ZoneOut` schema against real `seed_data.py` shapes, `business_type` forwarding, `X-API-Key` header, and non-200 handling.
- [ ] **5.10 Deduplicate CI + type `main.py`/`bot.py`.** Remove duplicate `ruff`/`mypy` calls in `ci.yml`; extend `mypy` to all source modules.

---

- *(4 completed `[x]` task(s) archived verbatim in `docs/TODO_ARCHIVE.md`.)*

## Phase 6 - Traction, Business & Competitions (Run in Parallel)

- [ ] **6.01 Competitor & Blue Ocean research.** Verify CARTO, Placer.ai, Nordic GIS players; build fact-backed ERRC grid in `docs/core_strategy.md`.
- [ ] **6.02 Customer discovery (highest business ROI).** Run 5–10 short interviews with Copenhagen vintage shops, kilo-sale organizers, and pop-up founders. Log pain points, willingness-to-pay, and feedback on CPI weights (`3.09`).
- [ ] **6.03 Pricing hypothesis.** Keep $49 / $299 strictly labelled as hypotheses until `6.02` validates them.
- [ ] **6.04 Free static landing page** (e.g. GitHub Pages) with interactive screenshots + GDPR-compliant waitlist.
- [ ] **6.05 Freemium tiers** — only after `1.26`, `2.01`–`2.03`, and real demand.
- [ ] **6.06 API-as-a-service** — only after checking OSM ODbL + Statistics Denmark licences and securing a pilot buyer.
- [ ] **6.08 Honest AI framing.** Document where deterministic CPI ends and generated narration begins (add `4.03` natural-language search only if independently justified).
- [ ] **6.09 Narrative log maintenance.** Append one verifiable line to `DECISIONS.md` after every milestone.
- [ ] **6.10 Competition rules & deadlines.** Record official rubrics/dates when available.
- [ ] **6.11 Pilot design-partner offer.** Recruit 1–2 Copenhagen re-commerce operators to test a real site-selection decision and publish an anonymized case study (real traction > hypothetical TAM).

---

- *(1 completed `[x]` task(s) archived verbatim in `docs/TODO_ARCHIVE.md`.)*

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
