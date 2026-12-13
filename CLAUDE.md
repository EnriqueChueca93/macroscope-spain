# Macroscope Spain: notes for Claude

Claude Code reads this file at the start of every session, on any computer. This repository is public: keep
personal details, e-mail addresses, passwords and tokens out of it.

- **What it is:** a static dashboard of the Spanish economy, in English and Spanish, built by Python from official
  data. Live at https://enriquechueca93.github.io/macroscope-spain/ (Spanish under `/es/`).
- **Where things are:** [README.md](README.md) explains the site and every module; [PLAN.md](PLAN.md) has each batch
  of work, what it produced and why. Look there before asking or searching widely.

## Every session

1. `git pull --rebase` first. GitHub updates the site twice a day by itself and commits the new data each time, so a
   local copy is always behind. If local data got in the way, `git checkout -- data` discards it.
2. Work on one computer at a time, and push before leaving it. GitHub is the one true copy; never copy folders
   between computers.

## Setting up a computer

Needs Git and Python 3.14 (the version GitHub builds with). In a terminal:

```bash
git clone https://github.com/EnriqueChueca93/macroscope-spain.git
cd macroscope-spain
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
git config user.name "Enrique Chueca"
git config user.email "37638411+EnriqueChueca93@users.noreply.github.com"
.venv/Scripts/python -m pytest -q
.venv/Scripts/python -m econpulse build
```

The first push asks the owner to sign in to GitHub in the browser: that is theirs to do. `EconPulse.exe` is optional
(`python scripts/build_launcher.py`).

## Commands

- `python` below means `.venv/Scripts/python`. Set `PYTHONIOENCODING=utf-8` when printing Spanish text or minus signs.
- `python -m econpulse build` (from saved data, a minute), `update` (fetch, then build), `status`, `forecasts`,
  `pending`, `confirm`.
- `python -m pytest -q`: no network needed, two to three minutes. Piping it to `tail` hides a failure from `&&`: use
  `set -o pipefail`.
- Preview: the `site-8767` server in `.claude/launch.json`. Reload the stylesheet past the cache after editing it.
- Spanish: add texts to the right `scripts/catalogue_*.py`, then run `python scripts/write_catalogue.py`; never edit
  `econpulse/locale/es.yaml` by hand. A build says how many texts are left, and it should say nothing.

## How the owner likes to work

- **Big requests: plan first, then small batches.** Write the plan in PLAN.md, do one batch, end it with something they
  can open, and check in before the next. Don't start later batches unasked, unless told to do them all.
- **Figures read from web pages or PDFs show "awaiting AI check"** until compared with the publisher's own document.
  Any new source of that kind follows the same pattern and is added to `econpulse/attention.py`.
- Small changes go straight to `main`, tested, with the result checked on the live site. Say plainly what was not
  checked, or when only a secondary source was available.
- Every visible change is in both languages, and checked on a phone and a laptop, in light and dark.
- Home page order (24 Nov 2026): latest releases, the economy at a glance, key indicators, the economy today, the tour,
  then the rest. All the older blocks stay.
- Share prices of individual companies are on hold: no free source allows them to be republished.
- The GDP nowcast is provisional, and is called so wherever it appears.

## Rules for fetching

- Always the honest user agent in `econpulse/config.py`. Never imitate a browser, get round a bot check or solve a
  CAPTCHA; if a site refuses, use another source and say so.
- Never put the owner's e-mail in a request. Passwords, tokens and repository settings are the owner's to handle.

## "Check the updates"

When the owner says this, or the GitHub issue labelled `ai-check` is open:

1. Pull, then run `python -m econpulse status` and `python -m econpulse pending`.
2. Check each item against the publisher's own document, read separately from the site's code:
   - **The Tesoro's debt list** (most weeks): `python scripts/check_tesoro.py` compares every security and lists what
     changed since the last check.
   - **Forecasts:** `python -m econpulse forecasts` shows the figures and their source. What worked before:
     - European Commission: the table on its "Economic forecast for Spain" page.
     - OECD: the Spain note in the Economic Outlook, and the StatLink Excel file under its table.
     - FUNCAS: Cuadro 1 of the Panel's page (consensus, highest and lowest; GDP in the first part, the rest in the second).
     - AIReF: the site reads it from the FUNCAS Panel, so check AIReF's own report (macro table, and the text for the deficit).
     - Banco de España: the projections table on its quarterly report page.
     - IMF: its database, read separately, and the published tables if they can be read.
     - Government: the ministry's own release.
   - **Pension documents:** `python -m econpulse assessments`.
3. If it agrees, record it: `python -m econpulse confirm <id> --against "what it was compared with"`, with `--note "..."`
   for the Tesoro's list (its note is shown on the site). If it doesn't, don't confirm: find out why and say so.
4. Commit only `data/*_checks.json`, pull, push. The push rebuilds the site, and the issue closes itself.

## Publishing

- A push to `main` runs the tests, builds and publishes in about five minutes. The runs are in the repository's Actions
  tab, also readable without signing in through `https://api.github.com/repos/EnriqueChueca93/macroscope-spain/actions/runs`.
- GitHub's Pages step sometimes fails on GitHub's side ("No artifacts named github-pages were found", "Deployment
  failed", a ten-minute timeout). The workflow tries once more by itself; if that fails too, the next run publishes,
  or the owner can press "Re-run jobs".
- Scheduled runs start hours late when GitHub is busy. That is normal.
- A conflict in `data/` while rebasing: during a rebase "ours" is GitHub's version and "theirs" the local one. Keep
  GitHub's, then re-apply only what was changed on purpose.

## Learned the hard way

- The OECD's database once served its previous edition for a run, just after a release. `econpulse/fetch.py` now keeps
  the newer edition it has.
- Eurostat is replacing the euro area of 20 countries (EA20) with 21 (EA21), dataset by dataset. "Query is ambiguous ...
  'geo': 0" means a code has gone.
- A series "not updating" is often just slow at its source: check there before changing `max_age_days`.
- Plotly keeps a chart's size when its box changes: purge it, or pass the new height.
- An element that starts hidden for an animation needs a rule for print too (the end of `static/style.css`).
