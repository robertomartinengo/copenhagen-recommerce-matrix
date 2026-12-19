# AGENTS.md — Copenhagen Re-Commerce Matrix

Universal project rules for every coding agent (Antigravity, Cline, Codex, Claude Code, Cursor, etc.).
If any rule conflicts with a user request, **stop and ask for confirmation**. Never interpret around a rule or bypass it.

## 0. Priority Order

1. **Secrets & personal data security** (inviolable).
2. **Budget zero** — free-tier tools, libraries, and services only.
3. **Honesty** — never invent numbers, sources, results, or features.
4. **Correctness & green tests.**
5. **Speed.**

## 1. Language & Style

- Reply to the user in **Italian**.
- Write **in English**: code, comments, docstrings, commit messages, `README.md`, `TODO.md`, `DECISIONS.md`, identifiers.
- Keep diffs small and targeted: **one task = one logical change**. No unrequested refactors.
- If a file, value, or decision is missing: ask **one precise question**. Do not guess.

## 2. Session Start & Handoff

1. Read `TODO.md` and `DECISIONS.md` (and only the code files needed for the requested task ID).
2. Follow the `TODO.md` order (`Phase 1.5` regressions first, then `Phase 3` -> `6`) unless the user asks otherwise.
3. State in 2–4 lines what you will change and which files you will touch, then proceed.
4. Never edit the same files concurrently across two agents. End every session with `TODO.md` updated (and a clean commit if requested/appropriate).

## 3. Environment (Windows / PowerShell / venv / no Docker)

- Shell is **Windows PowerShell 5.1**: never use `&&` (use `;` or separate commands).
- Run Python tools using the project venv:
  ```powershell
  $env:PYTHONUTF8 = "1"
  .\venv\Scripts\python.exe -m <module>
  ```
  (Or activate `.\venv\Scripts\activate` if policy allows; verify `sys.prefix` contains `venv`. Never change execution policy.)
- Never `pip install` outside the venv. Pin every new free dependency in `requirements.txt` (runtime), `requirements-batch.txt` (batch-only when split), or `requirements-dev.txt` (test/lint/type).
- Local Python is 3.13, **CI is 3.11**: keep code 3.11-compatible.
- Ignore `Dockerfile`, `docker-compose.yml`, `.devcontainer/`. **Do not use Docker.**
- Never run blocking servers (`uvicorn`, `streamlit run`, `python bot.py`) in the foreground. Test API with `pytest` + `TestClient`.
- Never run the Telegram bot locally with the production token (`Conflict` error).

## 4. Secrets & Privacy (Inviolable)

- **Never** read, print, search, copy, or quote `.env` (`type`, `cat`, `Get-Content`, `Select-String`, etc.).
- **Never** print environment variables (`Get-ChildItem Env:`, `dir env:`, `$env:NAME`, `set`, `printenv`).
- Programs/CLIs may read secrets internally from the environment via `python-dotenv`, but secret values must **never** appear in stdout, logs, tests, docs, examples, or commits.
- If a secret is accidentally exposed in output: **stop**, do not repeat it, report which secret was exposed and that it must be rotated.
- Update `.env.example` with variable **names and placeholder values only**.
- Never query `leads` to display names or emails; counts only.
- Never send personal data (names, emails, Telegram IDs/usernames) to any LLM.
- Keep `supabase/.temp/` in `.gitignore`.

## 5. Validation Loop (Before Finishing Code Changes)

Run in order inside the venv:
```powershell
$env:PYTHONUTF8 = "1"
.\venv\Scripts\python.exe -m pytest -q
.\venv\Scripts\python.exe -m ruff check .
.\venv\Scripts\python.exe -m mypy ai_reporter.py autorouting.py cpi_engine.py dashboard.py database.py pdf_generator.py privacy.py schemas.py seed_data.py --ignore-missing-imports
```
- When tests fail: fix the **code**, not the test (unless the test itself is wrong — explain why).
- Max **3 attempts** on the same error; then stop and summarize error, hypothesis, and attempts.
- Tests must **never** call real Supabase, Telegram, Render, or LLM APIs (use fakes/`monkeypatch`).
- For `dashboard.py` changes: run at least `py_compile dashboard.py` and ask the user to visually verify UI edits.
- On `429`/quota errors from an LLM provider: do not loop-retry; stop and report it.
- Only report **measured** numbers (test counts, coverage). Never estimate.

## 6. Database (Supabase CLI, Production Only)

No local Docker DB exists (`supabase start`/`reset`/`diff`/`pull` do not work). Allowed commands: `supabase --version`, `migration new <name>`, `migration list`, `db push --linked --dry-run`, `db push --linked`.
- Every schema change is an additive, repeatable migration file in `supabase/migrations/` (never edit applied migrations or change schema via web UI).
- Before `db push --linked`: show the SQL to the user, run `--dry-run`, and get **explicit approval**.
- Destructive operations (`DROP`, `TRUNCATE`, unfiltered `DELETE`, type changes, column removal) require explicit written confirmation from the user.
- **RLS must stay ON** on every `public` table, with **no policies/privileges** for `anon` or `authenticated`. Backend uses server-side `service_role` only.
- After any migration: update `supabase/schema.sql` and `DECISIONS.md`. Flag GDPR impact (minimisation, consent, erasure) for any change touching `leads`.

## 7. Git & Deploy

- Work on `main` and push to `origin main` only with passing tests and explicit task scope.
- Check `git status` and `git diff --stat` before committing. Stage explicit paths (`git add <file>` — never `git add .` or `-A`).
- Never commit `.env`, `venv/`, `__pycache__/`, generated `*.pdf`, or local Supabase files.
- Mandatory secret scan before commit (must return `False`):
  ```powershell
  git diff --cached --name-only
  git diff --cached | Select-String -Pattern "sb_secret_|sb_publishable_|rnd_|eyJ|\d{8,10}:[A-Za-z0-9_-]{35}" -Quiet
  ```
- Conventional Commits in English (`type(scope): imperative subject`, ≤72 chars, no trailing period). Types: `feat|fix|refactor|test|docs|chore|ci|perf`. Scopes: `api|bot|dashboard|cpi|pdf|ai|db|ci|docs|deps`.
- Forbidden without explicit request: `--force`, `--force-with-lease`, `--no-verify`, `git reset --hard`, `git clean -fd`, history rewrites.
- Prefer auto-deploy on push for Render. Do not modify Render env vars/settings via API. Verify `"status":"online"` after deploy.

## 8. Product & Documentation Rules

- **Source of truth for CPI:** `calculate_dynamic_cpi` in `cpi_engine.py` (weights read from `BUSINESS_PROFILES`). Any weight change updates tests + `DECISIONS.md`.
- **Executive UI design system:** `border-radius: 16px` on cards/map/table; salvia `#6E8E80`; map matches browser light/dark theme (`D-008`).
- Never leak raw exceptions or PII in API/bot responses or logs.
- Update `TODO.md` at the end of each task (`[x]` + date + verification, `[~]` + what remains, never delete IDs, mark unverified facts `VERIFY`).
- Update `DECISIONS.md` only for real architectural/product/security/data decisions (`### D-0XX Title`, mark replaced entries `Superseded by D-0XX`, tag unstated reasons `(inferred)`, append 1 verifiable line to `Narrative Log`).
- Keep `README.md` and `docs/core_strategy.md` honest; run `scripts/pitch_claims_audit.py` after editing them.

## 9. When to Stop and Ask

- Destructive or irreversible actions.
- Changes to keys, auth, permissions, or RLS.
- External sign-ups or paid dependencies.
- Scope drift outside the requested task.
- Two consecutive failures on the same step, or any doubt about a secret.

## 10. End-of-Task Summary (Italian, concise)

1. What changed and why.
2. Files touched.
3. Commands run and real output (pass/fail).
4. Commit hash/message & push status (if committed).
5. Updates to `TODO.md` / `DECISIONS.md`.
6. What remains + at most **one** question for the user.
