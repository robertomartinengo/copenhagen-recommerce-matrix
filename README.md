# ♻️ Copenhagen Re-Commerce Matrix

> **Status: Paused — 2026-12-24. Active development has stopped.**
>
> After exploring and reviewing the idea, I paused development because the business model in its current form did not support a sustainable recurring service. Key assumptions about the data, method and scope would need to be reconsidered before continuing.
>
> This repository remains public as a transparent record of the prototype and the lessons from testing the idea. Read the [project retrospective](docs/PROJECT_RETROSPECTIVE.md).

[![CI Pipeline](https://github.com/robertomartinengo/copenhagen-recommerce-matrix/actions/workflows/ci.yml/badge.svg)](https://github.com/robertomartinengo/copenhagen-recommerce-matrix/actions)
![Python Version](https://img.shields.io/badge/python-3.11-blue.svg)
![License](https://img.shields.io/badge/license-Proprietary-red.svg)

---

## Why Development Is Paused

- **The recurring business case was unproven.** The repository still lists customer interviews and pricing as open hypotheses. Without evidence that customers would return to this service and pay for it, the proposed recurring model did not have a solid basis.
- **The ranking needs stronger evidence.** The CPI weights are documented as product choices awaiting empirical validation. The internal offline review also found that two profiles produce nearly identical rankings, while some top-three results change when weights shift.
- **The data history was unfinished.** The repository records that the API still reads the older `copenhagen_zones` table and that `zone_metrics` is empty, so the planned time series and trend comparisons were not in place.
- **The exploration was still useful.** Building the prototype made the key next steps clearer: validate a repeat customer need, test the ranking against independent evidence, and establish a reliable history of source data before expanding the product.

## Historical Prototype Overview (As Left at Pause)

### Executive Overview

At the pause, the repository contained a prototype for comparing possible locations for circular fashion and second-hand retail in Greater Copenhagen. It combined demographic and income indicators with mapped textile collection points and second-hand or charity shops. The resulting rankings were exploratory indicators; they had not been shown to predict business outcomes.

---

## 🧮 Mathematical Model: Circular Potential Index (CPI)

The **CPI** score ($0.0 - 10.0$) is calculated as a weighted sum of three pillars — Supply, Demographics and Market Gap — with weights that depend on the selected business profile (`cpi_engine.py`, `BUSINESS_PROFILES`). The score is computed from the available data when requested; this does not mean the underlying data is a continuous live feed.

| Business profile | Supply ($w_1$) | Demographics ($w_2$) | Market Gap ($w_3$) | Sum |
|---|---:|---:|---:|---:|
| Vintage Premium | 0.20 | 0.40 | 0.40 | 1.00 |
| Kilo Sale | 0.50 | 0.30 | 0.20 | 1.00 |
| Upcycling | 0.40 | 0.20 | 0.40 | 1.00 |
| Curated Vintage | 0.33 | 0.33 | 0.34 | 1.00 |

$$\text{CPI} = (w_1 \cdot \text{Supply Score}) + (w_2 \cdot \text{Demographics Score}) + (w_3 \cdot \text{Market Gap Score})$$

* **Supply Score:** mapped textile collection points per resident, using OpenStreetMap data.
* **Demographics Score:** the 18-35 population share and average disposable income, scaled with min-max normalisation (see `D-016` in `DECISIONS.md`).
* **Market Gap Score:** mapped second-hand and charity shops per resident, using OpenStreetMap data.

These are prototype indicators. The repository does not establish that they predict commercial success.

---

## 🏛️ System Architecture

The repository contains a FastAPI backend, a Streamlit and PyDeck dashboard, Supabase database access, a Telegram bot, and PDF reporting. These describe the prototype's code; they do not imply that hosted services are currently running.

---

## 🛠️ Tech Stack & Dependencies

* **Backend & API:** FastAPI, Uvicorn, Pydantic v2
* **Database & Persistence:** Supabase (PostgreSQL)
* **Control Room & Visualization:** Streamlit
* **Reporting & Exports:** fpdf2, Pandas
* **Bot Interface:** python-telegram-bot
* **Code Quality & Testing:** pytest, pytest-cov, mypy, ruff

---

## ✨ Key Features & Deliverables

### 1. 🗺️ Spatial Heatmap (3D Column Map)

The code includes a 3D column map of Greater Copenhagen districts built with PyDeck ColumnLayer on a CARTO basemap. Column height scales with the CPI value; the map follows the browser light/dark theme.

### 2. 📊 District Comparison Table

The code includes a side-by-side district comparison with CPI and demographic indicators, sorted by CPI for the selected business profile.

### 3. 📄 Automated Executive PDF Generator

The code includes PDF summary generation with district ratings, pillar breakdowns, and a narrative section.

### 4. 🤖 Telegram Bot Assistant

The repository includes a conversational interface with:

* **Top zone query:** immediate chat consultation of the top district and key indicators.
* **PDF report:** on-demand generation of the executive PDF report (delivered in chat when the AI service is available, with a deterministic fallback).

---








## 🔒 Lead data and GDPR

The repository includes a Telegram lead funnel with a privacy notice and consent flow. The bot code stores contact and selection fields with consent metadata, and personal data is excluded from AI prompts. The TODO still records parts of the privacy and deletion flow as incomplete; deployment behavior was not checked for this retrospective.

The code includes the Telegram command `/delete_my_data`, a protected API deletion route, and a manually triggerable anonymisation workflow. See [PRIVACY.md](PRIVACY.md) for the notice and data handling details.

## 🧪 Testing & Quality Assurance

*The repository contains pytest tests and a CI workflow configured to run pytest, ruff and mypy:*

```bash
# Run the test suite with coverage report
pytest --cov=. --cov-report=term-missing

# Run static type checking
mypy ai_reporter.py autorouting.py cpi_engine.py dashboard.py database.py pdf_generator.py privacy.py schemas.py seed_data.py --ignore-missing-imports
```

---

## 📄 License

This software is proprietary and confidential. All rights reserved.
See `LICENSE` for full terms. No part of this software may be copied,
modified, or distributed without written permission from the copyright holder.
