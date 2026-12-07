# `data/input/` — CSV KKBEF1 per `copenhagen_stats.py`

Questa cartella contiene i CSV scaricati da **kk.statistikbank.dk** (table **KKBEF1**).
Sono necessari perché il sito comunale del Comune di Copenaghen blocca le richieste POST automatizzate.

## Cosa scaricare

Vai su https://kk.statistikbank.dk/, cerca **KKBEF1** ("Population by marital status, age, sex, district and time"), e scarica due CSV:

1. **Popolazione totale per distretto**
   - Variabili: area (distretto), età = "TOT" (totale), sesso = "Total", stato civile = "Total", tempo = ultimo trimestre disponibile
   - Salva come: `kkbef1_total.csv`

2. **Popolazione 18-35 per distretto**
   - Variabili: area (distretto), età = singole età 18-35, sesso = "Total", stato civile = "Total", tempo = stesso trimestre di sopra
   - Salva come: `kkbef1_18_35.csv`

## Formato atteso

I CSV devono avere almeno queste colonne (separatore `;` o `,`):
- Codice distretto (es. `1001`, `1002`, ... `1010`) — prima colonna o colonna che inizia con il codice
- Età (es. `TOT`, `18 years`, `19 years`, ... `35 years`)
- Popolazione (colonna numerica, ultima colonna)

## Come usare

```
python copenhagen_stats.py           # dry-run: stampa i valori calcolati
python copenhagen_stats.py --apply   # aggiorna seed_data.py
```

Il programma legge questi due CSV, calcola `share_18_35 = pop(18-35) / pop(total) * 100` per ogni distretto e aggiorna `seed_data.py`.

Frederiksberg (codice 147) viene scaricato automaticamente dall'API nazionale `api.statbank.dk` (tabella FOLK1A), quindi non serve un CSV per lui.
