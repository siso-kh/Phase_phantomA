# P6 · La Phrase fantôme

Mini-projet Sécurité informatique (3LI · ESSTHS · 2026/2027).

Two local tools:

1. **Extracteur de phrase** — finds the single valid official sentence of a Studrz P6 snapshot and returns the full proof.
2. **Audit des visites simulées** — applies the simulated anti-scraping rule to the visits CSV and reports the false-positive and true-positive rates.

All the code, data and tests are in the `phrase-fantome/` folder. The twelve steps, the design of each module and the measured results are in [`phrase-fantome/README.md`](phrase-fantome/README.md).

## Install

Requires Python 3.10+.

```bash
python3 -m venv .venv
.venv/bin/pip install -r phrase-fantome/requirements.txt
```

## Run

```bash
cd phrase-fantome
export PYTHONPATH=src

# One snapshot, indented JSON on the screen
../.venv/bin/python -m extract classify --file data/snapshots/01.html --pretty

# One snapshot, JSON file in a folder
../.venv/bin/python -m extract classify --file data/snapshots/04.html --out out

# Anti-scraping audit (baseline and alternative threshold)
../.venv/bin/python -m extract.audit

# Tests with the coverage gate
../.venv/bin/python -m pytest --cov
```

## Snapshot results

| Snapshot | State | Phrase |
| --- | --- | --- |
| `01.html` | `trouvée` | `–· TunisLa page est mise à jour.` |
| `02.html` | `trouvée` | unique official block |
| `03.html` | `absente` | none, the only block is archived |
| `04.html` | `ambiguë` | two valid texts |
| `05.html` | `trouvée` | `Démonstration` v991 decoy rejected |
| `06.html` | `trouvée` | end boundary excluded |
| `07.html` | `trouvée` | metadata in the footer |
| `08.html` | `trouvée` | Arabic text, RTL |

## Audit numbers

| Rule | Blocked legitimate (FPR) | Blocked automated (TPR) |
| --- | --- | --- |
| Baseline: `views_60s > 12`, or `views_60s > 6` and `decoys_60s >= 2` | 10/120 = **8.3 %** | 27/40 = **67.5 %** |
| Alternative: `views_60s > 8`, or `views_60s > 4` and `decoys_60s >= 2` | 20/120 = **16.7 %** | 31/40 = **77.5 %** |

Allow a visit when `challenge_pass == 1`. An empty class returns `non défini`.

## Live read

A robot browser is blocked by the site check. The project does not bypass it.

1. **Chrome extension (recommended).** Load [`phrase-fantome/extension/`](phrase-fantome/extension/) unpacked. It reads `#sec-bulletin` in your normal session. See its README for the steps.
2. **Paste in DevTools.** Open the page by hand, then paste [`phrase-fantome/tools/live_reader.js`](phrase-fantome/tools/live_reader.js).
3. **Prototype with a Chrome profile.** [`phrase-fantome/tools/live_profile.py`](phrase-fantome/tools/live_profile.py) opens its own profile and asks you to log in by hand. It is blocked by the site check, and it stays as a documented limit.

## Documents

- [`phrase-fantome/README.md`](phrase-fantome/README.md) — the twelve steps, one obstacle per step.
- [`phrase-fantome/docs/schema.md`](phrase-fantome/docs/schema.md) — the JSON contract. Examples are in `phrase-fantome/tests/golden/`.
- [`phrase-fantome/docs/audit.md`](phrase-fantome/docs/audit.md) — the audit rule and the numbers.
- [`PLAN.md`](PLAN.md) and [`BRAINSTORM.md`](BRAINSTORM.md) — the plan and the notes on the blocked automatic path.

## External assistance disclosure

AI tools (Freebuff coding agent) were used to help structure the plan, write the code and draft the documents. The results were checked against the practice snapshots, the CSV and the golden files. The reader ran once on the real logged-in page in the user's browser and returned `trouvée`. The extension was loaded unpacked in the same browser and worked. No browser was available in the build sandbox, so the extension and the live scripts were not run there.
