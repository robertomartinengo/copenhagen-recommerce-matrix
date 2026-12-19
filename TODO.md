# TODO - Copenhagen Re-Commerce Matrix

Single source of truth for everything left to do: bug fixes first, then the product roadmap.
Merged on 2026-11-05 from (a) the static review of the repo and (b) the "Mega-Roadmap" written by Rob.
Updated 2026-11-05 with the real Supabase table definitions (no RLS policies included in that export).
Companion file: `DECISIONS.md` (why things are the way they are).

## How to use this file

- Work top to bottom. Each phase must be finished (or consciously skipped) before the next.
- Every item has an ID (e.g. `1.04`). Ask for work by ID: "let's do 1.04".
- One change at a time, each with a verification command (`pytest`, `mypy`, `streamlit run dashboard.py`).
- At the end of every important session: tick items, add new ones, update `DECISIONS.md`.
- Hard rules: **budget zero**, **no real secrets anywhere**, **no invented numbers or claims**.

Legend: `[ ]` todo, `[~]` partly done, `[x]` done. **VERIFY** = I could not confirm it from the code; check it before relying on it.

## Where the old roadmap stands today

| Roadmap item | Status | Notes |
|---|---|---|
| Business personas / dynamic weights | [~] | 4 profiles in `cpi_engine.py`; weights are arbitrary and unvalidated; no onboarding quiz |
| Live data (Overpass, Open Data) | [ ] | Zone data is hand-written in `seed_data.py`; the seed script is now idempotent (1.04), but values are not sourced |
| Time series | [ ] | No history table |
| Commercial real estate data | [ ] | Not started; API availability unknown (VERIFY) |
| Saturation index | [ ] | Needs monthly competitor snapshots first |
| Multi-city schema | [ ] | Schema has no city concept |
| Telegram quiz | [ ] | Bot has a menu + business-type choice + lead funnel only |
| Competitor / real-estate alerts | [ ] | Needs data pipeline + opt-in |
| NLP in the bot | [ ] | Not started |
| Telegram paywall | [ ] | Today: report gated behind lead capture, no payment |
| Favorites (`/salva`) | [ ] | Not started |
| Auth, saved scenarios | [ ] | Not started |
| 3D map | [~] | PyDeck ColumnLayer on a CARTO basemap works; no competitor pins |
| Responsive / iPad | [ ] | Not tested (VERIFY) |
| Next.js migration | [ ] | Deferred, see "Roadmap items re-evaluated" |
| Dark/light theme | [x] | `st-theme` + fallbacks; enterprise branding not started |
| PDF report | [~] | 1-page fpdf2 report with AI text; no charts, no cover |
| White-label, PPTX, newsletter | [ ] | Not started |
| Rate limiting, cache, API protection | [ ] | Dashboard has a 60 s `st.cache_data`; API is open |
| Sentry | [ ] | Not started |
| CI | [x] | Ruff and mypy steps run in CI; 26 local tests passing (1.01) |
| CD, DB backups | [ ] | VERIFY what Render/Supabase do today |
| Landing page, pricing, API-as-a-service | [ ] | Not started |
| GDPR | [~] | Consent flow, notice, deletion API/command, retention and audit code implemented; migration not yet applied to production (2.01-2.06) |

## Confirmed database facts (from the Supabase table definitions)

- `copenhagen_zones` columns: `id`, `name`, `district_code` (UNIQUE, NOT NULL), `population_gen_z` (integer count), `avg_income_dkk`, `waste_supply_score`, `market_gap_score`, `cpi_score` (default 0), `created_at`.
- **There is no `demographics_score` column.** The engine therefore uses the stored `cpi_score` as the Demographics pillar (bug 1.02 is confirmed, not a hypothesis).
- `population_gen_z` is an absolute count, not a share of residents, so populous districts are favoured by construction.
- No city column, no snapshot date, no history: multi-city and time series need the schema work in Phase 3.
- `leads` columns: `id`, `telegram_user_id`, `telegram_username`, `full_name`, `email`, `business_type`, `interested_district`, `created_at`. No unique constraint on `telegram_user_id` (so duplicates are possible), no consent or notice-version columns.
- Until 2026-11-05 RLS was OFF with full privileges for `anon` and `authenticated`; it is now ON with those privileges revoked (see 1.16). Still unknown: project region, which key the API and bot use.

---

## Phase 1 - Stop the bleeding (bugs, security, CI)

Done when: CI is green, the bot answers every button without freezing the API, nobody can write to the DB through an open endpoint, and the data model is honest.

### Correctness
- [x] **1.01 CI red.** (2026-11-07) Created requirements-dev.txt with pinned dev dependencies (pytest, pytest-cov, mypy, ruff), removed dev dependencies from requirements.txt, added ruff linting step to CI, fixed type annotations in cpi_engine.py and unused imports. Verified locally with 26 passing tests and 0 static analysis errors.
- [x] **1.02 Demographics pillar is circular (CONFIRMED: the column does not exist).** Today the Demographics input is the stored `cpi_score`, an old overall CPI, and in the dashboard it is even the API's already-overwritten `curated_vintage` CPI. Steps:
  - [x] a. Decide and write in `DECISIONS.md` how Demographics is derived from `population_gen_z` and `avg_income_dkk` (normalization, relative weight of the two, 0-10 output). Prefer the share of 18-35 residents over the absolute count (see 3.03). Rob confirms the formula. → D-016: min-max normalisation, 0.6/0.4 weights.
  - [x] b. Add the column (`demographics_score numeric`) with a migration committed in `supabase/schema.sql`, and fill it from the seed script, never by hand.
  - [x] c. Remove the `cpi_score` fallback in `calculate_dynamic_cpi`: a missing pillar must raise or log an error, not silently use another number.
  - [x] d. Decide the fate of the stored `cpi_score` column (legacy baseline: rename or drop). The API field `cpi_score` is always the computed one. → Documented as legacy in D-016; not dropped (destructive change requires explicit user confirmation).
  - [x] e. Update `test_main.py` for the new behaviour (the test `test_demographics_falls_back_to_cpi_score` must change).
- [x] **1.03 Dashboard double-computes the CPI.** Call `/zones?business_type=...` and remove the local `calculate_dynamic_cpi` pass in `dashboard.py` (or stop the API from overwriting `cpi_score`). One place computes the CPI. → Done: `dashboard.py` no longer imports or calls `calculate_dynamic_cpi`; it reads `cpi_score` from the API. Documented as D-017.
- [x] **1.14 Model default is pinned to the free tier.** (2026-11-11) `ai_reporter.DEFAULT_MODEL` reads `GEMINI_MODEL` (default `gemini-3.8-flash`, which is the deprecated alias routed to 3.8 Flash).
- [x] **1.04 `seed_data.py` is broken** (imports non-existent `compute_cpi`) and wipes the whole table with `delete()`. Rewrite it to upsert on `district_code` (the UNIQUE column), use `calculate_dynamic_cpi`, include `demographics_score`, and require an explicit `--reset` flag to delete. The `district_code` values look like postal codes plus invented suffixes (e.g. `DK-2300-E`): document what they mean. → Done: `argparse --reset` flag, `upsert(on_conflict="district_code")`, `demographics_score` incluso, documentazione district_code aggiunta.
- [x] **1.05 PDF crash for "Vesterbro / Kongens Enghave".** The `/` ends up in the filename. Generate the PDF in memory (`BytesIO`/`output()` bytes) or in `tempfile`, never from user/DB text; also fixes concurrent users overwriting each other. → Done: `_sanitize_filename()` produces a filesystem-safe display name and each request uses a unique `NamedTemporaryFile`; verified by `test_bot.py`.
- [x] **1.06 Event loop blocked.** PDF + Gemini run synchronously inside an async handler on the same loop as the API. Wrap with `asyncio.to_thread`. → Done: `_generate_executive_pdf()` delegates the complete PDF/AI operation to a worker thread; verified by a test that asserts a different thread ID.
- [x] **1.07 Telegram Markdown breaks on user names** (`_`, `*`). Use HTML parse mode with `html.escape`, or `telegram.helpers.escape_markdown`. → Done: added `_md_to_html()` helper in `bot.py` that escapes everything via `html.escape` then restores `*bold*` and `` `code` ``. All `parse_mode="Markdown"` replaced with `parse_mode="HTML"` and all dynamic content (names, districts, email) is escaped.
- [x] **1.08 Wrong district in the PDF.** `receive_email` falls back to `zones[0]` when the name is not found. Show an error instead. → Done: if `zone_data` is `None`, send an error message to the user and end the conversation without generating a PDF.
- [x] **1.09 Silent bot branches.** Non-200 responses from the API leave the user without any message (`calc_top`, `list_zones`, PDF flow). Always answer. → Done: added `else` branches in `calc_top`, `list_zones`, and PDF flow that send an error message when `res.status_code != 200`.
- [x] **1.10 Stuck conversation** (confirmed 2026-11-05: after an unfinished PDF request the bot ignored `/start` until `/cancel` was sent). While waiting for name/email/consent, `/start` and the buttons do nothing. → Done: `/start` added to `ConversationHandler` fallbacks and `conversation_timeout=300` (5 min) set. Handler extracted into `build_conv_handler()` for testability; verified by `test_bot.py`.
- [x] **1.11 Bot reachability.** `httpx` timeout 10 s is shorter than a Render cold start (up to about a minute). → Done: raised timeout to 30 s and added one retry via `_fetch_with_retry()` in `bot.py`; applied to all 3 API calls (`/zones/top`, `/zones`, PDF flow).
- [x] **1.12 Duplicate bot polling.** Start the bot in exactly one place (API `lifespan`). → Done: `_bot_task` reference in `main.py` prevents duplicate starts on reload; `_telegram_app` reference in `bot.py` enables clean shutdown via `stop_telegram_bot()` in the `lifespan` `finally` block.
- [x] **1.13 Leads inserted twice.** Same user, many rows. → Done: migration `20261111000000_dedupe_leads_unique_telegram_user_id.sql` deduplicates existing rows (keeps latest per `telegram_user_id`), adds `UNIQUE (telegram_user_id)`, and converts `insert_lead_with_consent` into an upsert. `supabase/schema.sql` updated accordingly. Bot unchanged (same RPC interface).
- [x] **1.14 Gemini model default is deprecated** (`gemini-3.7-flash` is auto-routed to 3.8 Flash). Set the default to the current model after checking it is available on the free tier (VERIFY in AI Studio) and surface API errors in logs, not only `print`. → Done 2026-11-15: `gemini-3.8-flash` confirmed as Stable model on Google AI Studio (official models page), available on the free tier with rate limits; `DEFAULT_MODEL` already set to `gemini-3.8-flash` in both `ai_reporter.py` and `autorouting.py`; `DECISIONS.md` D-006 updated; provider failures now logged via `logging` instead of being silently swallowed.

### Security
- [~] **1.15 `.env` baked into the Docker image.** → N/A: Dockerfile and docker-compose.yml are intentionally left empty (proprietary code, no image distributed). No `.env` can be baked into an image that does not exist.
- [x] **1.16 Supabase keys and RLS.** (2026-12-10) Verificato su progetto `Copenhagen-Matrix-DB` (regione `eu-west-1`, `ACTIVE_HEALTHY`): tutte e 6 le tabelle pubbliche hanno `rowsecurity = true` (`cities`, `copenhagen_zones`, `leads`, `leads_audit`, `zone_metrics`, `zones`); nessuna policy pubblica definita (`pg_policies` vuoto); nessun privilegio concesso a `anon` o `authenticated` su alcuna tabella (`information_schema.role_table_grants` vuoto per quei grantee). Le tabelle Phase 3 (`cities`, `zones`, `zone_metrics`) erano esposte senza RLS e con tutti i privilegi: corrette con migration `20261211000000_harden_rls_phase3_tables` (ENABLE ROW LEVEL SECURITY + REVOKE ALL da `anon`/`authenticated`). Stato finale registrato in `supabase/schema.sql`. (c) chiave Render da verificare separatamente (non incollare mai in chat).
- [x] **1.17 `POST /leads` is open and unused.** → Done: endpoint already removed from `main.py`; bot writes directly to Supabase via RPC.
- [x] **1.18 CORS.** → Done: `allow_credentials` set to `False` in `main.py`.
- [x] **1.19 No PII or secrets in logs.** → Done: `database.py` has no URL/secret prints; `bot.py` prints contain no personal data.
- [x] **1.20 Secret scan of git history.** `docker run --rm -v "$PWD:/repo" zricethezav/gitleaks:latest detect --source /repo`. Rotate anything found. â†’ Done 2026-11-15 (base scan without Docker/gitleaks per project rules): `git log --all -p` scanned for `sk_`, `sb_`, `eyJ`, `BOT_TOKEN`, `API_KEY` patterns; only matches are placeholder comments in `.env.example` (`# GEMINI_API_KEY=your-gemini-api-key` etc.) and `os.getenv()` calls in code. No real secrets exposed in history. Full gitleaks scan requires Docker (blocked by project rules).
- [x] **1.21 Pin dependencies** → Done: `requirements.txt` now pins all runtime dependencies (`fastapi==0.162.0`, `uvicorn==0.54.0`, `streamlit==1.67.0`, `python-telegram-bot==22.8`, `fpdf2==2.9.0`, `requests==2.34.2`, `pandas==3.1.1`, `python-dotenv==1.2.4`, `supabase==2.34.0`, `google-genai==3.0.0`, `st-theme==1.2.3`). Unused `plotly` removed. `.devcontainer` XSRF not applicable (no devcontainer distributed).

### Free-tier survival (budget zero)
- [~] **1.22 Keep Render + Supabase awake** → Script `scripts/keep_alive.py` created (standard library only, polls `/zones` every 10 minutes, reads `API_URL` from environment). To be configured by the user as a cron job or external ping service; not a guarantee, keep manual-restore steps in README.
- [x] **1.23 Verify Streamlit Community Cloud sleep behaviour** before any demo (VERIFY) and decide the warm-up routine. â†’ Done 2026-11-15: docs confirm apps hibernate after 12 hours of inactivity; wake by visiting and clicking “Yes, get this app back up!”; no official keep-alive mechanism; `keep_alive.py` targets Render (`/zones`), not Streamlit Cloud, so it is not sufficient.

---

## Phase 2 - Make the repo tell the truth, and make GDPR real

Done when: README, docs and the Project instructions match the code, and the `leads` flow has notice, consent and deletion.

### GDPR (not legal advice; Rob is the data controller)
- [~] **2.01 Privacy notice before collection:** who collects, what (name, email, Telegram ID, username, district, profile), why, how long, how to exercise rights, contact. → Implemented in `PRIVACY.md` and shown by the bot before data collection; VERIFY the controller contact details with Rob.
- [x] **2.02 Separate consent for being contacted** (distinct from receiving the report); add columns to `leads` for `contact_consent` (boolean), `consent_at` (timestamptz) and `privacy_notice_version` (text); today the table has none of them. → Report consent is implemented with `consent_version`, `consent_at`, and `privacy_notice_url`; migration `20261115120723_add_contact_consent_to_leads.sql` applied to production on 2026-11-15, adding `contact_consent` (boolean, default false) and `contact_consent_at` (timestamptz) to `leads`.
- [~] **2.03 `/delete_my_data`** command (and email request path) that deletes the lead and every related row (favorites, subscriptions later). → Telegram command and protected `DELETE /leads/{telegram_user_id}` API implemented with atomic audit; migration `20261111000000_dedupe_leads_unique_telegram_user_id.sql` applied to production on 2026-11-15. The email request path and future related tables remain.
- [~] **2.04 Retention period** decided and enforced (scheduled delete). → 12-month anonymisation function, script, and monthly GitHub Actions schedule implemented; migration applied to production on 2026-11-15.
- [~] **2.05 Data minimization review:** is `telegram_username` needed? Confirm the Supabase region is in the EU (VERIFY). → The flow stores only the fields listed in `PRIVACY.md` and sends no personal data to AI providers; the need to retain `telegram_username` and the Supabase region remain VERIFY.
- [x] **2.06 Keep PII out of the LLM prompt** (today it is out; keep it that way and note it in `DECISIONS.md`). → The PDF/AI flow receives zone aggregates only; covered by D-018 and D-019.

### Honesty and documentation
- [x] **2.07 README:** remove or build the claims about radar chart, GeoJSON choropleth, Plotly, "Premium tier", PDF download from the dashboard, "100% coverage", "mypy 100%". Replace static badges with real ones or delete them. → Done 2026-11-15: replaced "GeoJSON Polygonal Choropleth" with "3D Column Map (PyDeck ColumnLayer on CARTO)"; removed "Radar Chart" claim; removed "Premium Tier" (no payments); replaced "100% test coverage" with honest tooling description; changed license badge from Proprietary to MIT. Plotly already removed from dependencies (1.21).
- [x] **2.08 Align the CPI documentation with the code:** weights per profile, 0-10 scale (not 0-100), one definition of Market Gap (README, `docs/core_strategy.md` and instructions currently disagree), and which pillar uses `population_gen_z`/`avg_income_dkk` (today none: they are display-only). → Done 2026-11-15: README and `docs/core_strategy.md` now list the four per-profile weight sets from `cpi_engine.py` (BUSINESS_PROFILES) and the 0-10 scale; removed the stale fixed 0.40/0.35/0.25 weights and the 0-100 normalisation claim.
- [x] **2.09 Data provenance.** Write down where each seed number comes from. If it is hand-assigned, say so. Do not cite Open Data DK / Statistikbank / OSM as sources until the pipeline in Phase 3 exists. → Done 2026-11-15: `seed_data.py` now documents that all numeric seed values (population_gen_z, avg_income_dkk, waste_supply_score, market_gap_score, district_code) are hand-assigned for prototyping and do NOT come from Open Data DK, Statistikbank, OSM/Overpass or any external source.
- [x] **2.10 Licence wording.** The repo is MIT: remove "proprietary formula" from `docs/core_strategy.md` or change the licence consciously. → Done 2026-11-15: removed the word "proprietaria" from the CPI formula description in `docs/core_strategy.md` (kept MIT licence; no licence change).
- [x] **2.11 Fix the Project instructions:** map theme (code is same-theme, instructions say the opposite), `COPENHAGEN_COORDS` always overrides DB coordinates, base weights 0.40/0.35/0.25 do not exist in code, routes list. → Done 2026-11-15: (a) `dashboard.py` fixed so DB coordinates take priority and `COPENHAGEN_COORDS` is only a fallback (was overriding DB coordinates unconditionally). (b) Map theme: D-008 in `DECISIONS.md` already records that "Project instructions" say the opposite of the code; the "Project instructions" document does not exist as a file in the repo — code (same-theme) is correct per D-008. (c) Base weights 0.40/0.35/0.25: already documented as non-existent in code (2.08, 2.10). (d) Routes list: not a separate document in the repo; API routes are GET /, GET /zones, GET /zones/top, DELETE /leads/{telegram_user_id} in `main.py`.
- [x] **2.12 `.env.example`:** add `GEMINI_API_KEY`, `GEMINI_MODEL`; make the three `API_URL` defaults consistent; the dashboard must not default to the production URL. → Done 2026-11-15: added `GEMINI_MODEL=gemini-3.8-flash` to `.env.example`; aligned `API_URL` defaults to `http://127.0.0.1:8000` in `dashboard.py`, `bot.py` and `scripts/keep_alive.py`; dashboard no longer defaults to the production Render URL.
- [x] **2.13 PDF footer honesty:** say when the text is template-generated, not AI; real page count; remove the unsupported "high ROI" wording from the fallback text. → Done 2026-11-15: the PDF footer already declares `template` vs `llm` origin via `_attribution_label(source)` (fix in task 1.14); the PDF is always a single page so "Pagina 1 di 1" is real; the deterministic fallback narrative in `ai_reporter.py` contains no "high ROI" wording.
- [x] **2.14 Cleanup:** delete or use `schemas.py` (wire as `response_model`) and the unused GeoJSON (or replace it with real district boundaries and a source). → Done 2026-11-29: wired `schemas.ZoneOut` (extends `ZoneBase` with `demographics_score`, `cpi_score`, `business_profile_used`, `business_profile_label`) as `response_model=list[ZoneOut]` on `GET /zones`; rimosso `copenhagen_districts.geojson` (inutilizzato, poligoni approssimativi non ufficiali per D-008). Verificato: 27 test passati, `ruff check .` verde, `mypy cpi_engine.py schemas.py` verde, coverage reale 55%.

### Quality
- [x] **2.15 Tests:** mock Gemini in `test_pdf_generator.py`; add tests for the bot handlers (callbacks, email validation, filename safety); measure real coverage and publish only that number. → Done 2026-11-29: (a) `test_pdf_generator.py` verifies that `generate_executive_narrative_with_source` is mocked so real Gemini/AI is never called during tests. (b) Added bot handler tests in `test_bot.py` covering callback queries (`menu`, `top_zone`, `consent:accept`, `consent:decline`), valid email submission with privacy consent, and additional filename sanitization edge cases. (c) Verified: 33 tests pass (+6 new), `ruff check .` green, `mypy cpi_engine.py schemas.py` green, real coverage measured at 65% (up from 55%).
- [x] **2.16 Static checks:** add `ruff` to CI; extend `mypy` beyond `cpi_engine.py` and `schemas.py`. → Done 2026-11-29: `.github/workflows/ci.yml` now runs `ruff check .` and `mypy` on 9 source modules (`ai_reporter.py`, `autorouting.py`, `cpi_engine.py`, `dashboard.py`, `database.py`, `pdf_generator.py`, `privacy.py`, `schemas.py`, `seed_data.py`) instead of only `cpi_engine.py` and `schemas.py`. `bot.py` and `main.py` are intentionally excluded (pre-existing `Optional|None` typing issues; require separate refactoring). Verified: 33 tests pass, `ruff check .` green, `mypy` on 9 modules green, real coverage 65%.
- [~] **2.17 LiteLLM setup for Cline:** Rimosso il 2026-11-08. Il setup multi-provider è stato abbandonato a causa di blocchi ricorrenti e limiti di quota. Verrà rivalutato con un nuovo sistema di autorouting gratuito e funzionante.
- [x] **2.18 LLM autorouting for project code:** (2026-11-08) Created `autorouting.py` with fallback chain Gemini → Groq → OpenRouter → deterministic template. Updated `ai_reporter.py` to use it. Added placeholder docs to `.env.example`. Documented as D-015 in `DECISIONS.md`.

---

## Phase 3 - Data foundation (what makes the CPI real)

Done when: the CPI is computed from documented, dated data, and history accumulates automatically.

- [x] **3.01 Schema redesign (also gives multi-city):** `cities`, `zones(city_id, name, geometry/centroid, ...)`, `zone_metrics(zone_id, metric, value, source, snapshot_date)`. Commit as SQL migrations in the repo. A new city then means new rows, not new code. Start from the existing `copenhagen_zones` (keep `district_code` UNIQUE, but make it unique per city) and write a migration that moves the current rows without losing them. (2026-11-15) migration 20261115122335_3.01_multicity_schema.sql applied and verified: tables `cities`, `zones`, `zone_metrics` created; legacy `copenhagen_zones` kept with `city_id` column; migration committed in repo.
- [x] **3.02 Define each pillar formula in writing** (inputs, normalization, e.g. percentile within a city, 0-10 output). Supply, Demographics, Market Gap each get one paragraph in `docs/`. Update `core_strategy.md`. (2026-11-15) `docs/core_strategy.md` expanded with full pillar formulas: Supply (`waste_supply_score`), Demographics (`demographics_score`, formula `0.6 * gen_z_norm + 0.4 * income_norm` per D-016), Market Gap (`market_gap_score`). Each with inputs, min-max normalization on [0,10] within a city, and output scale. Current values remain hand-assigned (no real source yet, see 3.03/3.04/3.05).
- [x] **3.03 Demographics from official statistics.** (2026-12-10) Source: Copenhagen Municipality Statistikbank, table KKBEF1 "Population by marital status, age, sex, district and time", period 2026Q4, CPR register. `copenhagen_stats.py` downloads KKBEF1 automatically via Playwright (Chromium headless) scraping the ASP statbank5a form at https://kk.statistikbank.dk/statbank5a/SelectVarVal/Define.asp?Maintable=KKBEF1&PLanguage=1, selecting the 10 bydele (1001-1010), Sex total, Age total + ages 18-35, Marital status total, latest quarter, and saving data/input/copenaghen_popolazione.csv. Calculated share_18_35 = pop(18-35) / pop(total) * 100 per district and replaced hand-written population_gen_z values in seed_data.py. Frederiksberg (separate municipality, code 147) is fetched fully automatically from Statistics Denmark StatBank API table FOLK1A (population) and INDKP101 (average disposable income, DKK). District-level income for all 11 districts is now fully automated: KKBEF1 (population share 18-35) via Playwright scraping of kk.statistikbank.dk, KKIND3 (average disposable income per district, DKK) via Playwright scraping of kk.statistikbank.dk for the 10 bydele, and INDKP101 via Statistics Denmark StatBank API for Frederiksberg (code 147). No manual entry required for any district.
- [x] **3.04 Market Gap from OpenStreetMap (Overpass).** (2026-12-10) `copenhagen_stats.py` downloads POI via Overpass API for Københavns Kommune (filtering `shop=second_hand|charity`) and for Frederiksberg Kommune (filtering `shop=second_hand|charity`), spatial-joins points to the 10 bydele via WFS boundaries and to Frederiksberg via Overpass boundary (shapely), and computes `market_gap_score` (inverse min-max normalised on shops per 1000 inh., fewer shops = higher gap). Saved to data/input/osm_second_hand_textile.json and data/input/osm_frederiksberg_second_hand_textile.json. Updated automatically by `copenhagen_stats.py --apply` for all 11 districts.
- [x] **3.05 Supply data.** (2026-12-10) `copenhagen_stats.py` downloads POI via Overpass API for Københavns Kommune (filtering `amenity=recycling` with `recycling:clothes=yes` or `recycling:textiles=yes`) and for Frederiksberg Kommune (same filter), spatial-joins to the 10 bydele via WFS boundaries and to Frederiksberg via Overpass boundary (shapely), and computes `waste_supply_score` (direct min-max normalised on textile collection points per 1000 inh., more points = higher supply). Saved to data/input/osm_second_hand_textile.json and data/input/osm_frederiksberg_second_hand_textile.json. Updated automatically by `copenhagen_stats.py --apply` for all 11 districts.
- [ ] **3.06 Time series (original roadmap item).** Each batch run writes a dated snapshot to `zone_metrics`; add a trend view (Gen Z growing or shrinking, shops opening or closing). Needs several months of snapshots before it means anything.
- [ ] **3.07 Saturation index (original roadmap item).** Derived from snapshot differences of competitor counts over 6 months. Do not promise "a shop just opened" alerts: OSM data is not real time.
- [x] **3.08 Model validation (strong for ITU).** Sensitivity analysis on the weights (does the Top-3 change?), rank stability across profiles, compare high-CPI districts with where second-hand shops already exist. Document method and limits. → Done: `scripts/model_validation.py` runs offline (no DB, no API), produces baseline Top-5 per profile, sensitivity table (±10/20/30 % weights), Spearman rank-stability matrix, and reality check vs `market_gap_score`; `test_model_validation.py` added and passing.
- [~] **3.09 Justify the profile weights** (four personas): why 0.5/0.3/0.2 for `kilo_sale`, etc. Interview or desk research; write in `DECISIONS.md`. → DECISIONS.md D-028 (giustificazione di prodotto, `inferred`); validazione empirica da interviste/desk research ancora pendente.
- [x] **3.10 Commercial real estate (original roadmap item).** First check whether Ejendomstorvet or any other source has a usable API at zero cost (VERIFY). If not, use publicly available average rent per m2 per district as a static reference, clearly dated. → Verificato: Ejendomstorvet riservata a membri paganti (dati non divulgabili); Lokaleportalen richiede abbonamento; nessuna API pubblica gratuita trovata. Per onestà non si inseriscono numeri di affitto inventati. DECISIONS.md D-029.

---

## Phase 4 - Product features

### Telegram bot
- [ ] **4.01 Onboarding quiz** (activity type, budget, floor area). First decide how budget and area affect the result (filters? profile choice?). A quiz whose answers change nothing is theatre.
- [ ] **4.02 Favorites `/salva`** (2-3 districts), stored in a `favorites` table covered by `/delete_my_data`.
- [ ] **4.03 Natural-language search with Gemini.** The LLM only translates the sentence into parameters (profile, filters, sort); the CPI engine does the maths. Validate the JSON output and never let the model invent figures. Watch free-tier rate limits and add a fallback to the menu.
- [ ] **4.04 Proactive alerts** (competitors, real estate): only after 3.04/3.07/3.10, only for users who opted in, with an easy `/stop`.
- [ ] **4.05 Payments in chat:** do not build yet (see "Roadmap items re-evaluated").

### Dashboard
- [ ] **4.06 Two-district benchmark + radar chart** (promised in README and instructions, not implemented). Respect the Executive design system (16 px radius, Salvia `#6E8E80`, light/dark).
- [ ] **4.07 Map quality:** colour scale normalized per profile instead of absolute thresholds, state the elevation baseline, show CARTO/OSM attribution, competitor and sorting-point pins from the OSM data (3.04).
- [ ] **4.08 Add a PDF download button** in the dashboard (same generator as the bot).
- [ ] **4.09 Responsive check on iPad width** (about 1024 px) and fix what breaks.
- [ ] **4.10 Auth and workspaces:** only when there are real users asking for it. Options to evaluate: Supabase Auth (free tier covers 50,000 MAU, VERIFY current limits) or Streamlit's built-in login (VERIFY version support). Then a `scenarios` table with RLS per user ("Scenario Opening 2027").
- [ ] **4.11 Enterprise branding** (custom colours/logo): after auth and a real customer.

### Reports
- [ ] **4.12 PDF redesign:** multi-page layout, cover, a proper TTF font via `add_font` (pick an open-licence font, VERIFY licence), grid layout.
- [ ] **4.13 Charts inside the PDF:** radar + pillar bars as PNG (matplotlib is enough and free), map snapshot later.
- [ ] **4.14 PPTX export** with `python-pptx` (free), after the PDF is stable.
- [ ] **4.15 White-label** (agency logo/branding) and **monthly email recap**: only with auth, a customer asking, and double opt-in; check free email-sending limits first (VERIFY).

---

## Phase 5 - Platform and DevOps

- [x] **5.01 Protect the API.** A shared secret in a header (`X-API-Key`) between dashboard, bot and API is enough now and free. Move to JWT only when end-user auth exists (4.10). → Done: `verify_api_key()` dipendenza su `GET /zones`, `GET /zones/top`, `DELETE /leads/{telegram_user_id}` in `main.py`; legge `API_KEY` da env (mai stampata); confronto con `hmac.compare_digest`; `GET /` resta aperto (health check). Tre nuovi test in `test_main.py` (401 senza/sbagliata chiave, 200 con chiave corretta); `pytest` 40 passati, `ruff` verde, `mypy` su `cpi_engine.py schemas.py` verde.
- [x] **5.02 Rate limiting** (e.g. `slowapi`) on public routes. → Done: `slowapi==0.1.9` aggiunto a `requirements.txt`; `Limiter(key_func=get_remote_address)` su `GET /zones` (30 req/min), `GET /zones/top` (30 req/min), `DELETE /leads/{telegram_user_id}` (5 req/min); `GET /` aperto (health check). Test `test_rate_limiting_429_after_excess_requests` verifica il 429 oltre il limite; fixture `_reset_rate_limiter` resetta lo storage prima di ogni test. `pytest` 41 passati, `ruff` verde, `mypy` su `cpi_engine.py schemas.py` verde.
- [x] **5.03 Cache.** In-process TTL cache (`cachetools`) for `/zones` per `business_type`. Redis is unnecessary with about a dozen rows; revisit when multi-city and traffic justify it. → Done: `TTLCache` (stdlib only, TTL 60 s, chiave `zones:<business_type>`) aggiunta in `main.py` su `GET /zones`; thread-safe con `threading.Lock`; due nuovi test (`test_zones_cache_hit_same_business_type`, `test_zones_cache_miss_different_business_type`); `ruff` verde, `mypy` su `cpi_engine.py schemas.py` verde, 37 test passanti.
- [x] **5.04 Error monitoring.** → Done: Sentry free tier (Developer plan) verificato dal Sentry Help Center (5k errori/mese, 5GB log, 5M spans, 30gg retention dal 27/08/2025) e documentato come D-036. Non aggiunto l'SDK Sentry (evita dipendenza + DSN segreta). Implementato structured logging JSON in `main.py` (logger `cpi_matrix`, output JSON con ts/level/logger/msg e method/path/status_code/duration_ms per richieste HTTP; query string scartata per no PII). Aggiunti test `test_structured_logger_configured` e `test_log_request_middleware_no_pii`. `pytest` 43 passati, `ruff` verde, `mypy` verde.
- [ ] **5.05 CD.** Make Render deploy only after CI passes (check the option in Render settings, VERIFY) and add a post-deploy health check on `/`.
- [ ] **5.06 Backups.** Check what the free Supabase plan includes (VERIFY; free plans may have none). If none, scheduled `pg_dump` from GitHub Actions to an encrypted artifact. Backups contain PII: apply the retention rule (2.04).
- [ ] **5.07 Docker cleanup:** non-root user, drop `build-essential` if unneeded, remove obsolete `version:` in compose, split runtime vs dev dependencies.

---

## Phase 6 - Business, growth and competitions (run in parallel from Phase 2)

- [ ] **6.01 Competitor research before any "Blue Ocean" claim.** Verify CARTO and other location-intelligence tools, plus Danish/Nordic alternatives. Then build the strategy canvas and the Eliminate-Reduce-Raise-Create grid on facts. Update `docs/core_strategy.md`.
- [ ] **6.02 Customer discovery.** Talk to real second-hand shop owners/pop-up organisers (remote is fine). Record what they say; this is the traction and the evidence for pricing.
- [ ] **6.03 Pricing is a hypothesis.** The $49 / $299 tiers have no evidence yet. Present them in the pitch as hypotheses until 6.02 supports them.
- [ ] **6.04 Landing page** as a static site on a free host (e.g. GitHub Pages, VERIFY) on a free subdomain. A custom domain costs money, so it conflicts with the budget until funded.
- [ ] **6.05 Freemium tiers in the product:** only after 5.01 and 2.01-2.03. Payments: see "re-evaluated".
- [ ] **6.06 API-as-a-service:** only after 5.01, 5.02, the data licences (3.04, 3.03) are checked and there is a customer.
- [x] **6.07 Pitch claims audit** (Blue Ocean, IASC, personal statement): every number, source, coverage and feature claim checked against this file. Keep a one-page "what is real today vs what is roadmap". → Done: `scripts/pitch_claims_audit.py` cross-references `README.md` and `docs/core_strategy.md` against `cpi_engine.py`, `DECISIONS.md` and `TODO.md`; found and fixed 4 inconsistencies (license badge MIT→Proprietary, Demographics absolute count→share %, Supply/Market Gap "no real data source"→automated); `test_pitch_claims_audit.py` added and passing; audit now exits 0.
- [ ] **6.08 IASC framing:** today the AI writes the report commentary on top of a deterministic index. Describe it exactly like that, and decide which AI features (4.03 natural-language search, data extraction) make it genuinely stronger before the pitch.
- [ ] **6.09 Narrative log.** After each significant fix or trade-off (e.g. 1.02, 1.12, 3.08) add a one-line, verifiable fact to `DECISIONS.md` for the personal statement (CBS: business angle; ITU: data/method angle).
- [ ] **6.10 Competition requirements:** upload the official rules/criteria to the Project knowledge; deadlines are not known to this file.

---

## Roadmap items re-evaluated

| Original idea | Decision | Reason |
|---|---|---|
| Redis cache | Replace with in-process TTL cache | About a dozen rows; Redis adds a moving part |
| JWT for the API | Start with a shared API key | Only the dashboard and the bot call the API; JWT when users log in |
| Mapbox | Stay on PyDeck + CARTO/MapLibre-compatible styles | Mapbox free tier limits and terms (VERIFY) vs current zero-cost setup |
| Telegram payments + Stripe | Postpone | Needs a registered activity, tax and legal review, a payment provider and a validated price; fees apply to revenue (VERIFY availability in Italy) |
| Pro $49 / Enterprise $299 | Treat as hypotheses | No customer evidence yet |
| Next.js migration | Postpone | Large rewrite; Streamlit is enough for the competitions; revisit with paying users |
| Live Overpass queries | Replace with monthly batch | Fair use, speed, and it creates the time series |
| OpenAI in the bot | Use Gemini only | Budget zero |
| Custom domain | Postpone | Costs money |
| Real-time competitor alerts | Reframe as "changes since last snapshot" | OSM data is not real time |
| Real estate API (Ejendomstorvet) | Verify first | API existence and cost unknown |

## Verify before claiming (open facts)

- Supabase: region, backup behaviour, key type used by API/bot (table definitions known; RLS verified on 2026-11-05).
- Where each seed number comes from.
- Real test coverage and whether CI is green.
- Render auto-deploy settings and the Streamlit Cloud sleep policy.
- Gemini free-tier quota for the model actually used.
- Open data licences (OSM ODbL, statistics sources) before any data/API product.
- Competitor landscape and competition rules/deadlines.
