# Copenhagen Re-Commerce Matrix — Strategic Core

## 1. Circular Potential Index (CPI) Formula
La formula per valutare il potenziale di un quartiere/zona per la moda circolare e il re-commerce:

$$	ext{CPI} = (w_1 \cdot 	ext{Supply}) + (w_2 \cdot 	ext{Demographics}) + (w_3 \cdot 	ext{Market Gap})$$

### Definizione delle Variabili (Scala 0 - 10):
Il CPI è calcolato con pesi che dipendono dal profilo di business selezionato (`cpi_engine.py`, `BUSINESS_PROFILES`):

| Business profile | Supply ($w_1$) | Demographics ($w_2$) | Market Gap ($w_3$) | Sum |
|---|---:|---:|---:|---:|
| Vintage Premium | 0.20 | 0.40 | 0.40 | 1.00 |
| Kilo Sale | 0.50 | 0.30 | 0.20 | 1.00 |
| Upcycling | 0.40 | 0.20 | 0.40 | 1.00 |
| Curated Vintage | 0.33 | 0.33 | 0.34 | 1.00 |

### Supply pillar — `waste_supply_score` (0-10)
**Inputs:** textile waste density (estimated kg of textile waste per capita per year in the district), number of municipal textile collection bins/sorting points, recoverable material volume estimate.
**Normalization:** min-max normalisation on [0, 10] across all districts within the same city: `normalised = (value - min) / (max - min) * 10`, computed separately for each input component and then averaged. A district with the highest waste supply in the city scores 10, the lowest scores 0.
**Output:** 0-10 score where higher means more textile waste/supply available for re-commerce.
**Current state:** values are updated automatically by `copenhagen_stats.py` (Overpass/WFS for supply; KKBEF1/KKIND3/INDKP101 for demographics and income). Some income values for the 10 Copenhagen bydele remain hand-assigned pending a free district-level income API (see TODO 3.03, D-026).

### Demographics pillar — `demographics_score` (0-10)
**Inputs:** `population_gen_z` (share (%) of residents aged 18-35), `avg_income_dkk` (average annual disposable income in DKK).
**Normalization:** min-max normalisation on [0, 10] across all districts within the same city for each input separately, avoiding the bug where absolute `population_gen_z` automatically favoured populous districts.
**Formula:** `demographics_score = 0.6 * gen_z_normalised + 0.4 * income_normalised` (decision D-016 in `DECISIONS.md`; implemented in `seed_data.py::compute_demographics_score`).
**Output:** 0-10 score where higher means a stronger demographic fit for second-hand retail.

### Market Gap pillar — `market_gap_score` (0-10)
**Inputs:** resident population, count of existing second-hand/vintage shops, count of textile collection points, competition density per capita.
**Normalization:** min-max normalisation on [0, 10] across all districts within the same city: `normalised = (value - min) / (max - min) * 10`, computed per component and averaged.
**Output:** 0-10 score where higher means a larger unmet market opportunity (more demand relative to existing second-hand supply).
**Current state:** values are updated automatically by `copenhagen_stats.py` (Overpass POI + WFS/OSM boundaries; see TODO 3.04/3.05, D-027).

## 2. Strategia di Posizionamento
- **Oceano Blu:** A differenza dei sistemi GIS tradizionali (es. CARTO) focalizzati solo sul footfall pedonale e su affitti di centro città, il CPI scova quartieri ad alto potenziale di approvvigionamento e presenza Gen Z, abbattendo i costi fisici per le micro-imprese.
- **Canale Telegram (Zero-UI):** Interfaccia istantanea e asincrona per eliminare l'attrito d'uso rispetto ai software di Location Intelligence complessi.
