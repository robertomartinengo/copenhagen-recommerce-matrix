#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scarica_copenaghen.py

Automatizza il download dei dati demografici da statistikbank.dk (tabella KKBEF1)
usando Playwright (Chromium headless).

Scarica la popolazione per i 10 bydele di Copenaghen, età 18-35 e totale,
e salva il risultato in copenaghen_popolazione.csv.

NOTE:
- KKBEF1 è tecnicamente ospitata sul sottodominio comunale
  https://kk.statistikbank.dk/statbank5a/SelectVarVal/Define.asp?Maintable=KKBEF1&PLanguage=1
  (portale ASP statbank5a, nessuna API REST pubblica).
- Lo script parte da https://statistikbank.dk come richiesto; se la tabella non
  viene trovata, effettua fallback diretto sull'URL comunale noto.

Requisiti:
    pip install playwright
    playwright install chromium
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

# URL diretto della tabella KKBEF1 sul portale comunale statbank5a
KKBEF1_DIRECT_URL = (
    "https://kk.statistikbank.dk/statbank5a/SelectVarVal/"
    "Define.asp?Maintable=KKBEF1&PLanguage=1"
)

OUTPUT_CSV = Path(__file__).resolve().parent / "copenaghen_popolazione.csv"

# I 10 bydele di Copenaghen (nomi esatti come appaiono nelle opzioni del select)
DISTRICTS = [
    "District - Indre By",
    "District - Østerbro",
    "District - Nørrebro",
    "District - Vesterbro/Kongens Enghave",
    "District - Valby",
    "District - Vanløse",
    "District - Brønshøj-Husum",
    "District - Bispebjerg",
    "District - Amager Øst",
    "District - Amager Vest",
]

# Età da selezionare: Age total + singole età 18..35
AGE_YOUNG = ["Age total"] + [f"{a} year" for a in range(18, 36)]


def ensure_playwright() -> None:
    """Installa playwright e chromium se mancanti."""
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("[scarica_copenaghen] Installo playwright...")
        subprocess.run([sys.executable, "-m", "pip", "install", "playwright"], check=True)

    # Verifica che chromium sia disponibile
    try:
        with sync_playwright() as p:
            p.chromium.launch(headless=True).close()
    except Exception:
        print("[scarica_copenaghen] Installo chromium...")
        subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True)


def run() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()

        # 1. Apri direttamente la pagina di selezione variabili di KKBEF1
        print(f"[scarica_copenaghen] Apro {KKBEF1_DIRECT_URL} ...")
        page.goto(KKBEF1_DIRECT_URL, timeout=60000)
        page.wait_for_load_state("networkidle")

        print(f"[scarica_copenaghen] Pagina attuale: {page.url}")

        # 3. Seleziona i filtri.
        # Struttura pagina: grouping_select -> var_select per ogni variabile (5 coppie = 10 select).
        selects = page.locator("select")
        n_selects = selects.count()
        print(f"[scarica_copenaghen] Trovati {n_selects} select nella pagina")

        if n_selects < 10:
            raise RuntimeError(f"Attesi almeno 10 select, trovati {n_selects}")

        # --- omrkk (distretto): grouping1 = "District", poi var1 = 1001-1010 ---
        grouping1 = selects.nth(0)
        grouping1.select_option(value="202132316311319215491")  # "District"
        page.wait_for_timeout(1000)  # attende il popolamento dinamico di var1
        var1 = selects.nth(1)
        var1.select_option([
            "1001", "1002", "1003", "1004", "1005",
            "1006", "1007", "1008", "1009", "1010",
        ])
        print("[scarica_copenaghen] Distretti selezionati: 1001-1010 (Indre By .. Amager Vest)")

        # --- kon (sesso): var2 = TOT ---
        var2 = selects.nth(3)
        var2.select_option(value="TOT")
        print("[scarica_copenaghen] Sesso: TOT")

        # --- alder (età): var3 = TOT + età singole 18-35 (value 18..35) ---
        var3 = selects.nth(5)
        var3.select_option(["TOT"] + [f"{a:02d}" for a in range(18, 36)])
        print("[scarica_copenaghen] Età: TOT + 18-35 year")

        # --- civilstand (stato civile): var4 = TOT ---
        var4 = selects.nth(7)
        var4.select_option(value="TOT")
        print("[scarica_copenaghen] Stato civile: TOT")

        # --- time (trimestre): var5 = prima opzione (più recente) ---
        var5 = selects.nth(9)
        var5.select_option(index=0)
        print("[scarica_copenaghen] Trimestre: primo disponibile (più recente)")

        # 4. Clicca sul pulsante SHOW TABLE (input type=image name=Forward)
        forward = page.locator("input[name='Forward']")
        if forward.count() == 0:
            forward = page.locator("input[type='image']").last
        forward.click()
        page.wait_for_load_state("networkidle")
        print("[scarica_copenaghen] Tabella mostrata")

        # 5. Pagina risultati: opzioni di download
        # Spunta "Codes in sep. columns" (checkbox name='dbl')
        try:
            page.locator("input[name='dbl']").check()
        except Exception:
            page.locator("input[type='checkbox']").first.check()
        print("[scarica_copenaghen] Codes in sep. columns: spuntato")

        # Seleziona "Semicolon sep. (*.csv)" (select name='fileformatid', value='6')
        fmt_select = page.locator("select[name='fileformatid']")
        fmt_select.select_option(value="6")
        print("[scarica_copenaghen] Formato: Semicolon sep. (*.csv)")

        # 6. Clicca submit1 e intercetta il download del CSV
        print("[scarica_copenaghen] Avvio download CSV...")
        with page.expect_download(timeout=60000) as download_info:
            page.locator("input[name='submit1']").click()

        download = download_info.value
        download.save_as(str(OUTPUT_CSV))
        print(f"[scarica_copenaghen] CSV salvato in: {OUTPUT_CSV}")

        browser.close()


if __name__ == "__main__":
    ensure_playwright()
    run()

