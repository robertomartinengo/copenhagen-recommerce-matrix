# Project status: Paused (2026-12-24). This repository is a public historical snapshot; do not restart feature development without an explicit reopening decision.

# AGENTS.md — Copenhagen Re-Commerce Matrix

Universal one-shot rules (Codex, Antigravity, Claude Code, Cline, Cursor). Verbose archive: `docs/AGENT_NOTES_ARCHIVE.md`.

## Short Command Shorthand
- Triggers (case-insensitive, full user message): `task <ID>` (e.g. `task 1.25`, `Task 3.12`) selects that TODO.md task; `prossima task` (e.g. `Prossima task`) selects the first open task in file order, skipping only completed or explicitly blocked/pending tasks.
- Treat either trigger as a complete instruction: run Pre-Task Auto Sync first, then inspect only the selected TODO.md task and apply current environment and read-budget rules.
- If missing, complete, none open, ambiguous, or requiring unstated live/destructive/manual actions or actions unavailable offline in cloud, stop without edits or commit. For `prossima task`, name the first offline, unblocked executable task in one line; do not start it.
- Otherwise execute in scope, run only relevant checks (offline in cloud), and apply Auto Commit & Push Policy; report UI push/merge if cloud prevents direct push.
- Finish in max 8 lines (6 remote): task ID and title, changed files, command/test results, commit hash, and push result.

## Task Completion Sync in TODO.md
- Same execution and commit: update the detail and `## Open Tasks Index` together. `[x]`: detail `[x]` (optional brief `YYYY-MM-DD` note; never guess the in-progress commit hash), remove index row. `[~]`: detail `[~]` with one line on what's missing; keep index row `(~)`. `[!]`: detail `[!]` with one line on the blocker; keep index row `(!)`.
- Before commit, run `Select-String` on the task ID in `TODO.md`: `[x]` must be absent from the index; partial/blocked must have matching `(~)`/`[~]` or `(!)`/`[!]` states. Stop and report discrepancies.
- `prossima task`: scan `## Open Tasks Index` top to bottom, skip `(!)`, select the first `( )` only after confirming its detail is not `[x]`; stop and report discrepancies. Mention remaining `(~)` IDs in one line; do not start them automatically.
- Every task's final report must state its TODO status (`TODO.md`: `<ID> → ...`), the remaining `( )` count and `(~)`/`(!)` IDs, and Git status, commit hash, and push result; say `working tree pulita` when status is empty.

## Priority & Style
1. Secrets/PII security (inviolable). 2. Budget zero (free tiers only). 3. Honesty (no invented numbers/claims). 4. Correctness & green tests. 5. Speed.
- Reply in **Italian**; write code, comments, commits, docs, identifiers in **English**.
- One task = minimal diff. No unrequested refactors. Missing decision/value: ask **1** question.

## 1. Verified Commands (`.github/workflows/ci.yml` & `requirements-dev.txt`)
PowerShell 5.1 (no `&&`; use `;`) *(su Windows locale)*. Python 3.13 local, **3.11 CI** (`$env:PYTHONUTF8="1"`, `.\venv\Scripts\python.exe`).
- `ruff check .` (`ruff==0.9.9`)
- `mypy ai_reporter.py autorouting.py cpi_engine.py dashboard.py database.py pdf_generator.py privacy.py schemas.py seed_data.py --ignore-missing-imports` (`mypy==1.15.0`)
- `pytest --cov=. --cov-report=term-missing` (`pytest==8.3.4`, `pytest-cov==6.0.0`)
- No blocking servers (`uvicorn`, `streamlit run`, `python bot.py`) in foreground. No Docker. No `pip install` outside `venv`.

## Local Windows vs Remote Cloud (Linux)
- Windows locale: PowerShell 5.1 (`;`, never `&&`), `.\venv\Scripts\python.exe`, and Auto Commit & Push Policy on `main` apply.
- Remote Linux containers (including Codex Cloud): use bash/sh and the active container tools (`python`, `pytest`, `ruff`, `mypy`); never use `C:\...` or `.\venv\Scripts\python.exe` paths.
- Remote environments have no real `.env` or live secrets; tests must remain fully offline with fakes/mocks and the `.invalid` placeholders from `ci.yml` (and `conftest.py`, if present).
- Windows and cloud/tablet tasks follow the same post-task staging, secret-scan, Conventional Commit, and push policy on `main` or the current branch. If cloud/sandbox permissions, auth, network, or PR-only policy physically prevent pushing to `main`, do not force or bypass controls; leave the clean commit on its branch/workspace and report that only UI push/merge remains.
- Prefer self-contained tasks that can be tested offline. Defer live Streamlit visual checks, Telegram bot checks, Supabase migrations, and `--apply` runs.
- In the report, list manual or visual checks deferred until returning to the Windows PC.

## 2. Read Budget & Navigation (MANDATORY)
- Check `docs/CODE_MAP.md` before opening any `.py` >200 lines; read only needed `[Lstart-Lend]` ranges.
- Check `docs/DATA_SCHEMAS.md` instead of opening `data/input/*`.
- Skip `supabase/config.toml` unless task touches local Supabase config.
- Open `TODO.md` / `DECISIONS.md` only for a referenced ID (use top index table first).

## 3. Architecture & Coupling
- **API:** `main.py` (FastAPI, `X-API-Key`, `slowapi`, `TTLCache`, JSON logs, bot lifespan) + `schemas.py` (`ZoneOut`).
- **CPI:** `cpi_engine.py` (`calculate_dynamic_cpi`, `BUSINESS_PROFILES`; scale 0-10).
- **Bot/PDF/AI:** `bot.py` (lead funnel, consent, `/delete_my_data`) -> `pdf_generator.py` -> `ai_reporter.py` -> `autorouting.py` (Gemini->Groq->OpenRouter->template).
- **Dashboard:** `dashboard.py` (Streamlit/PyDeck; UI: `border-radius: 16px`, `#6E8E80`, browser theme `D-008`).
- **Data/DB:** `copenhagen_stats.py` -> `seed_data.py` -> `database.py` -> `supabase/migrations/`.
- **Couplings:** `bot.py` ↔ `main.py` ↔ `schemas.py` ↔ `privacy.py` ↔ `database.py` ↔ `supabase/migrations/` (`X-API-Key`, `business_type`, GDPR RPCs, `population_gen_z` type/unit).

## 4. One-Shot Execution, Security, DB & Git
- **Scope:** Minimal diff. Run targeted `pytest` on touched files + relevant `ci.yml` checks. Max 3 retries on same error; stop on `429`/quota.
- **Secrets/GDPR:** Never read/print `.env*` or env vars. Never edit `data/input/*` or `.env*`. No PII (`leads` names/emails/Telegram IDs) in logs, stdout, or LLM prompts. Tests use fakes/`monkeypatch` only.
- **Supabase (prod only):** Additive migrations in `supabase/migrations/`; show SQL + `db push --linked --dry-run` + approval before push. Destructive ops (`DROP`, `TRUNCATE`, type change, unfiltered `DELETE`) need written confirmation. **RLS ON** on all `public` tables, zero `anon`/`authenticated` grants/policies (`service_role` only).
- **Git:** Explicit `git add <file>` (never `.`/`-A`). Conventional Commits (`type(scope): subject`, ≤72 chars). No `--force`/`--no-verify`/`reset --hard`. Secret scan staged diff before commit (`sb_secret_|sb_publishable_|rnd_|eyJ|\d{8,10}:[A-Za-z0-9_-]{35}`).
- **Docs:** Update `TODO.md`/`DECISIONS.md` (`D-0XX`) on real changes; run `scripts/pitch_claims_audit.py` after editing `README.md`/`docs/core_strategy.md`. Report measured numbers only.
- **Summary (Italian, short):** changes, files, real outputs, commit/push, doc updates, next step + max 1 question.

### Pre-Task Auto Sync
- At the start of every local or remote task, run `git status`; if `origin` exists, the working tree is clean, and HEAD is attached, run `git pull --ff-only` on the current branch before reading or editing files.
- If local changes, conflicts, detached HEAD, or a non-fast-forward pull prevent sync, stop and report; never use `reset --hard`, automatic rebase, or silent stash.

### Auto Commit & Push Policy
- After the task is complete and all required relevant checks pass (docs/Markdown only: `git diff --check`), commit and push automatically. If a check fails, do not commit or push.
- An explicit user instruction to skip commit/push for a task always takes precedence.
- Stage only task files with `git add <file1> <file2>`. Never use `git add -A` or `git add .`; never commit `.env*`, secrets, temporary files, `_scratch_archive/`, or unrelated working-tree changes.
- Before committing, run `git status` and `git diff --cached --stat`; confirm staging contains no secrets or out-of-scope files.
- Use a short Conventional Commit including the task ID when present (e.g. `feat: ... (task 3.06)` or `chore: ...`), then run `git push` on the current branch. On PowerShell 5.1 use `;`, never `&&`. Never use `--force` or `--force-with-lease`.
- If push fails (divergence, detached HEAD, network, authentication, or hook), stop without rewriting history and report that the local commit is ready but push failed.
- Always report the local commit hash and whether `git push` succeeded, failed, or was skipped.

### Full-Access Safety Guardrails
- Run live scripts, Supabase commands, or HTTP actions only when explicitly requested; never initiate `--apply`, `seed_data.py`, Render deploy, bot polling/messages, or lead anonymization.
- Never read/print `.env*` except `.env.example`, secret values, or environment values; never edit `.env*`.
- Never edit `data/input/*`, `.github/workflows/*`, or `supabase/config.toml` unless explicitly requested; never rewrite an applied migration.
- Never force-push, `git reset --hard`, or `git clean -fd`; destructive SQL needs written confirmation, and recursive deletion is limited to task-created temporary paths.
- If push is rejected because the remote advanced, stop and report; never pull/rebase automatically or rewrite history.
- Commit/push only complete, unambiguous tasks after required checks pass; leave partial or ambiguous work uncommitted.
- `ci.yml` runs on pushes to `main`/`master` and passes Supabase credentials to `pytest`; tests must use fakes and never write to a live DB.
- `update-demographics.yml` is scheduled/manual and creates a branch/PR after changing data; `anonymize-leads.yml` is scheduled/manual and writes to Supabase. Never dispatch either without an explicit request.
