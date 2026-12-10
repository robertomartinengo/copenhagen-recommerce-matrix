# `data/input/` — CSV KKBEF1 per `copenhagen_stats.py`

Questa cartella contiene il CSV scaricato da **kk.statistikbank.dk** (table **KKBEF1**).

## Come funziona

`copenhagen_stats.py` scarica automaticamente il CSV tramite **Playwright** (Chromium headless)
e lo salva come `copenaghen_popolazione.csv`. Non è necessario scaricare nulla a mano.

Il CSV contiene:
- Popolazione totale per distretto (riga "Age total")
- Popolazione per età singola 18-35 (righe "18 year" ... "35 year")
- I 10 bydele di Copenaghen (codici 1001-1010)

## Se il download automatico fallisce

Il sito `kk.statistikbank.dk` è un portale ASP legacy (statbank5a). Se i selettori cambiano,
scarica manualmente il CSV da https://kk.statistikbank.dk/ (tabella KKBEF1, distretti 1001-1010,
età 18-35 + totale, trimestre più recente) e salvamelo come `copenaghen_popolazione.csv`.

## Come usare

```
python copenhagen_stats.py           # dry-run: stampa i valori calcolati
python copenhagen_stats.py --apply   # aggiorna seed_data.py
```

Il programma calcola `share_18_35 = pop(18-35) / pop(total) * 100` per ogni distretto
e aggiorna `seed_data.py`.

Frederiksberg (codice 147) viene scaricato automaticamente dall'API nazionale `api.statbank.dk`
(tabella FOLK1A), quindi non serve un CSV per lui.
