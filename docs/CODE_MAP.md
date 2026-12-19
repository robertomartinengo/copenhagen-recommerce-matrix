# CODE_MAP

Auto-generated AST index of non-test Python files. Read targeted line ranges instead of whole large files.

## `copenhagen_stats.py` (1150 lines)
- `ensure_shapely()` [L147-L158] — Installa shapely se mancante.
- `_clean_number(raw)` [L161-L169] — Converte una stringa numerica danese in int.
- `ensure_playwright()` [L172-L188] — Installa playwright e chromium se mancanti.
- `download_kkbef1_csv()` [L191-L251] — Scarica KKBEF1 da kk.statistikbank.dk via Playwright e salva in data/input/.
- `download_kkind3_csv()` [L254-L316] — Scarica KKIND3 (reddito medio per distretto) da kk.statistikbank.dk via Playw...
- `fetch_frederiksberg_population()` [L319-L383] — Scarica popolazione di Frederiksberg da FOLK1A (API nazionale).
- `fetch_frederiksberg_income()` [L386-L436] — Scarica reddito medio disponibile pro capite di Frederiksberg da INDKP101 (AP...
- `download_wfs_bydel()` [L439-L448] — Scarica confini distretti (bydele) da WFS del Comune di Copenaghen (EPSG:4326).
- `download_osm_poi()` [L451-L460] — Scarica POI OpenStreetMap (negozi second-hand/charity, raccolta tessili) via ...
- `overpass_get_with_retry(params, max_retries)` [L463-L485] — Esegue una GET su Overpass API con retry ed backoff esponenziale.
- `download_frederiksberg_boundary()` [L499-L557] — Scarica il confine di Frederiksberg Kommune da Overpass e salva come GeoJSON.
- `download_osm_poi_frederiksberg()` [L560-L569] — Scarica POI OpenStreetMap per Frederiksberg (negozi second-hand/charity, racc...
- `load_frederiksberg_polygon()` [L572-L583] — Carica il poligono di Frederiksberg dal GeoJSON.
- `load_osm_points_frederiksberg()` [L586-L608] — Carica punti OSM per Frederiksberg e restituisce lista di {lat, lon, tipo}.
- `load_district_polygons()` [L611-L630] — Carica poligoni distretti da WFS GeoJSON.
- `load_osm_points()` [L633-L658] — Carica punti OSM e restituisce lista di {lat, lon, tipo}.
- `_wfs_name_to_seed_name(navn)` [L661-L675] — Mappa nome danese WFS -> nome usato in seed_data.py.
- `assign_points_to_districts(districts, points)` [L678-L692] — Assegna ogni punto OSM al distretto contenente e conta per tipo.
- `calculate_supply_gap_scores(counts, populations)` [L695-L729] — Calcola waste_supply_score e market_gap_score normalizzati 0-10.
- `_update_seed_scores(path, waste_scores, gap_scores, frb_waste, frb_gap)` [L732-L789] — Aggiorna waste_supply_score e market_gap_score in seed_data.py.
- `_update_seed_income(path, incomes)` [L792-L809] — Aggiorna avg_income_dkk in seed_data.py per i distretti specificati.
- `_parse_copenaghen_popolazione_csv(path)` [L812-L881] — Parsa il CSV KKBEF1 scaricato da kk.statistikbank.dk via Playwright.
- `_parse_kkind3_csv(path)` [L884-L934] — Parsa il CSV KKIND3 scaricato da kk.statistikbank.dk via Playwright.
- `fetch_copenhagen_population()` [L937-L953] — Scarica (se necessario) e parsa KKBEF1 per Copenaghen.
- `calculate_shares(cph_data, frb_data)` [L956-L970]
- `_update_seed(path, shares)` [L973-L989]
- `main()` [L992-L1146]

## `bot.py` (525 lines)
- `_md_to_html(text)` [L29-L38] — Converte i semplici marcatori Markdown (*grassetto*, `codice`) in HTML,
- `async _fetch_with_retry(client, url)` [L42-L59] — Esegue una GET con un retry in caso di timeout o errore di rete.
- `async start_command(update, context)` [L75-L91]
- `async handle_callback(update, context)` [L94-L268]
- `async receive_name(update, context)` [L271-L282]
- `async _generate_executive_pdf(zone_data, filename)` [L290-L300] — Generate the PDF outside the event-loop thread.
- `async receive_email(update, context)` [L303-L416]
- `async delete_my_data(update, context)` [L419-L447] — Delete all data stored for the requesting Telegram user.
- `async cancel(update, context)` [L450-L452]
- `build_conv_handler()` [L455-L481] — Build the lead-generation conversation handler.
- `async start_telegram_bot()` [L484-L505]
- `async stop_telegram_bot()` [L508-L521] — Ferma pulitamente il bot Telegram (chiamato dallo shutdown del lifespan).

## `scripts/model_validation.py` (280 lines)
- `_prepare_zones()` [L35-L42] — Attach a computed ``demographics_score`` to every seed zone.
- `_manual_cpi(zone, weights)` [L45-L50] — Recompute CPI with arbitrary weights (used for sensitivity analysis).
- `_ranking(zones, profile)` [L53-L59]
- `_ranking_with_weights(zones, weights)` [L62-L67]
- `_spearman(pos_a, pos_b)` [L70-L82]
- `_sensitivity(zones, profile)` [L85-L112] — Vary each pillar weight by ±10 / ±20 / ±30 %, renormalise, check Top-3.
- `_stability_matrix(zones)` [L115-L129]
- `_reality_check(zones)` [L132-L162] — Compare high-CPI districts with market_gap_score (shops already present).
- `_fmt_pct(weights)` [L165-L168]
- `build_report(zones)` [L171-L271]
- `main()` [L274-L276]

## `dashboard.py` (322 lines)
- `stretch_kwargs(fn)` [L26-L29]
- `_is_dark_hex(color)` [L39-L46] — True/False in base alla luminosita' di un colore #rrggbb, None se non leggibile.
- `get_browser_theme()` [L49-L70] — Tema attivo nel browser: 'light' o 'dark'.
- `fetch_raw_zones()` [L122-L125]
- `get_sage_gradient(score, theme)` [L154-L158]

## `pdf_generator.py` (270 lines)
- `_attribution_label(source)` [L6-L10] — Etichetta footer che dichiara l'origine del testo narrativo.
- `_sanitize_filename(name)` [L13-L26] — Sostituisce i caratteri non sicuri per i filesystem con underscore.
- `_clean_text(text)` [L29-L42] — Converte e pulisce il testo rimuovendo caratteri non supportati da FPDF stand...
- `class B2BExecutivePDF` [L44-L98] methods: __init__(), rounded_rect(), draw_progress_bar()
- `generate_executive_pdf(zone_data, filename)` [L100-L270]

## `main.py` (272 lines)
- `class TTLCache` [L39-L64] methods: __init__(), get(), set(), clear() — Cache in-process con time-to-live, thread-safe.
- `async lifespan(app)` [L72-L94]
- `class _JsonFormatter` [L132-L145] methods: format() — Formatter JSON che include i campi `extra` passati al logger.
- `async _log_request(request, call_next)` [L159-L177] — Middleware di logging strutturato: logga ogni richiesta senza PII.
- `verify_api_key(x_api_key)` [L180-L189] — Verifica la chiave API condivisa (TODO 5.01).
- `read_root()` [L193-L194]
- `delete_lead(request, telegram_user_id, x_lead_delete_token, _)` [L199-L231] — Delete all lead data for a Telegram user after an authenticated request.
- `get_zones(request, business_type, _)` [L237-L261]
- `get_top_zone(request, business_type, _)` [L266-L272]

## `seed_data.py` (199 lines)
- `_normalise_0_10(value, vmin, vmax)` [L142-L146] — Normalizza un valore su scala 0-10 usando min-max. Se vmin==vmax restituisce ...
- `compute_demographics_score(zone)` [L149-L157] — Calcola il punteggio Demographics (0-10) da population_gen_z e avg_income_dkk.
- `run_seed(reset)` [L160-L186]

## `scarica_copenaghen.py` (164 lines)
- `ensure_playwright()` [L58-L72] — Installa playwright e chromium se mancanti.
- `run()` [L75-L158]

## `scripts/pitch_claims_audit.py` (151 lines)
- `_read(path)` [L20-L21]
- `_cpi_weights()` [L24-L38] — Parse BUSINESS_PROFILES from cpi_engine.py without importing it.
- `audit()` [L41-L130]
- `main()` [L133-L147]

## `ai_reporter.py` (75 lines)
- `generate_executive_narrative(zone_data, business_type)` [L7-L10] — Genera un'analisi executive (testo LLM o fallback deterministico).
- `generate_executive_narrative_with_source(zone_data, business_type)` [L13-L52] — Genera l'analisi executive restituendo la tupla (testo, sorgente).
- `_fallback_narrative(name, cpi, gen_z, avg_income, business_label)` [L55-L75] — Fallback deterministico professionale se l'API non risponde.

## `autorouting.py` (133 lines)
- `_call_gemini(prompt)` [L31-L54]
- `_call_groq(prompt)` [L57-L86]
- `_call_openrouter(prompt)` [L89-L118]
- `call_llm_with_fallback(prompt)` [L121-L133] — Try LLM providers in order: Gemini -> Groq -> OpenRouter.

## `cpi_engine.py` (50 lines)
- `class BusinessProfile` [L4-L6]
- `calculate_dynamic_cpi(zone_data, business_type)` [L27-L49] — Calcola il punteggio CPI dinamico pesato in base al modello di business selez...

## `database.py` (16 lines)
- *(script / no top-level defs)*

## `privacy.py` (7 lines)
- *(script / no top-level defs)*

## `schemas.py` (22 lines)
- `class ZoneBase` [L3-L9]
- `class ZoneOut` [L12-L22] — Zona restituita dall'API con il CPI ricalcolato al volo.

## `scripts/anonymize_leads.py` (24 lines)
- *(script / no top-level defs)*

## `scripts/fetch_demographics.py` (223 lines)
- `fetch_statbank_data(table_id, variables)` [L64-L86] — Chiama l'endpoint DATA della StatBank API e restituisce il JSON parsato.
- `list_available_tables(limit)` [L89-L107] — Elenca le tabelle StatBank disponibili (per scoprire il codice corretto).
- `_extract_values(data)` [L110-L117] — Estrae le righe dati dalla risposta StatBank in formato dizionario.
- `compute_gen_z_share(rows)` [L120-L141] — Calcola la share 18-35 per distretto dalle righe StatBank.
- `_read_seed(path)` [L144-L145]
- `_update_seed(path, shares)` [L148-L165] — Sostituisce i valori population_gen_z in seed_data.py con quelli reali.
- `main()` [L168-L219]

## `scripts/keep_alive.py` (45 lines)
- `poll_once()` [L16-L35]
- `main()` [L38-L41]

## `scripts/render_deploy.py` (13 lines)
- `trigger_deploy()` [L4-L10]

## Test Coverage Map

| Module | Test file |
|---|---|
| `copenhagen_stats.py` | MISSING |
| `bot.py` | `test_bot.py` |
| `scripts/model_validation.py` | `test_model_validation.py` |
| `dashboard.py` | MISSING |
| `pdf_generator.py` | `test_pdf_generator.py` |
| `main.py` | `test_main.py` |
| `seed_data.py` | MISSING |
| `scarica_copenaghen.py` | MISSING |
| `scripts/pitch_claims_audit.py` | `test_pitch_claims_audit.py` |
| `ai_reporter.py` | `test_ai_reporter.py` |
| `autorouting.py` | MISSING |
| `cpi_engine.py` | `test_main.py` (unit tests) |
| `database.py` | MISSING |
| `privacy.py` | MISSING |
| `schemas.py` | MISSING |
| `scripts/anonymize_leads.py` | MISSING |
| `scripts/fetch_demographics.py` | MISSING |
| `scripts/keep_alive.py` | MISSING |
| `scripts/render_deploy.py` | MISSING |

## Database Schema Summary

- **`copenhagen_zones`**: id:SERIAL, name:TEXT, district_code:TEXT (UNIQUE), population_gen_z:INTEGER, avg_income_dkk:NUMERIC, waste_supply_score:NUMERIC, market_gap_score:NUMERIC, cpi_score:NUMERIC, demographics_score:NUMERIC, city_id:BIGINT, created_at:TIMESTAMPTZ
- **`cities`**: id:BIGSERIAL, code:TEXT, name:TEXT, centroid_lat:NUMERIC(10,7), centroid_lon:NUMERIC(10,7), population_gen_z:INTEGER, created_at:TIMESTAMPTZ
- **`zones`**: id:BIGSERIAL, city_id:BIGINT -> cities(id), name:TEXT, district_code:TEXT, population_gen_z:INTEGER, avg_income_dkk:NUMERIC, waste_supply_score:NUMERIC, market_gap_score:NUMERIC, created_at:TIMESTAMPTZ | Constraints: UNIQUE (city_id, district_code)
- **`zone_metrics`**: id:BIGSERIAL, zone_id:BIGINT -> zones(id), metric:TEXT, value:NUMERIC, snapshot_date:DATE, source:TEXT, created_at:TIMESTAMPTZ | Constraints: UNIQUE (zone_id, metric, snapshot_date)
- **`leads`**: id:SERIAL, telegram_user_id:BIGINT (UNIQUE), telegram_username:TEXT, full_name:TEXT, email:TEXT, business_type:TEXT, interested_district:TEXT, consent_version:TEXT, consent_at:TIMESTAMPTZ, privacy_notice_url:TEXT, contact_consent:BOOLEAN, contact_consent_at:TIMESTAMPTZ, created_at:TIMESTAMPTZ
- **`leads_audit`**: id:BIGINT, action:TEXT, actor:TEXT, occurred_at:TIMESTAMPTZ, affected_rows:INTEGER
- **Indexes:** idx_cities_code ON cities(code); UNIQUE idx_cities_code_unique ON cities(code); idx_zones_city_id ON zones(city_id); idx_zones_city_name ON zones(city_id, name); idx_zone_metrics_zone_id ON zone_metrics(zone_id); idx_zone_metrics_snapshot_date ON zone_metrics(snapshot_date)
- **RLS ON (no `anon`/`authenticated` grants or policies):** `leads_audit`, `cities`, `zones`, `zone_metrics` (`service_role` only).
- **GDPR/Lead RPCs (`SECURITY DEFINER`):** `anonymize_leads_older_than()`, `delete_lead_data()`, `insert_lead_with_consent()`
- **Migrations:** `20261110215036_add_gdpr_lead_consent.sql`, `20261111000000_dedupe_leads_unique_telegram_user_id.sql`, `20261115120723_add_contact_consent_to_leads.sql`, `20261115122335_3.01_multicity_schema.sql`
