"""Wrapper di copenhagen_stats.py per l'automazione dei dati demografici.

Questo script resta come punto d'ingresso per il workflow
.github/workflows/update-demographics.yml. Delega tutto il lavoro a
copenhagen_stats.py, che scarica i dati da:

- Copenhagen Municipality Statistikbank (kk.statistikbank.dk), tabella KKBEF1
  (scaricata automaticamente via Playwright/Chromium headless e salvata in
  data/input/copenaghen_popolazione.csv).
- Statistics Denmark StatBank API (api.statbank.dk), tabella FOLK1A
  per Frederiksberg (comune separato, codice 147).

Usage:
    python scripts/fetch_demographics.py           # dry-run
    python scripts/fetch_demographics.py --apply   # aggiorna seed_data.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from copenhagen_stats import main  # noqa: E402


if __name__ == "__main__":
    main()
