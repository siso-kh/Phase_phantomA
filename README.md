# P6 · La Phrase fantôme

Mini-projet Sécurité informatique (3LI · ESSTHS · 2026/2027).

Two local tools:

1. **Extracteur de phrase** — finds the single valid official sentence of a Studrz P6 snapshot and returns the full proof.
2. **Audit des visites simulées** — applies the simulated anti-scraping rule to the visits CSV and reports the false-positive and true-positive rates.

All code, data and tests are in the `phrase-fantome/` folder. This README states the twelve steps, how to run each one and how to test.

## Layout

```
phrase-fantome/
  src/extract/   Python package (scope, discover, metadata, validate, capture, normalize, clock, classify, emit, cli, audit, live)
  data/          snapshots, examples, logs, schema
  tests/         test suite (109 tests)
  docs/          contract, audit note, scenario, checklist, screenshots
  extension/     Chrome extension (MV3) live reader
  tools/         manual DevTools reader and prototypes
```

## Install

Requires Python 3.10+.

```bash
python3 -m venv .venv
.venv/bin/pip install -r phrase-fantome/requirements.txt
```

For the optional live path, also install:

```bash
.venv/bin/pip install -r phrase-fantome/requirements-live.txt
```

## Environment variables

Set these before every run:

```bash
cd phrase-fantome
export PYTHONPATH=src
export P6_FIXED_NOW=2026-12-22T00:00:00Z
```

`PYTHONPATH=src` lets Python find the package. `P6_FIXED_NOW` fixes the clock so two runs give the same bytes.

## Run

```bash
cd phrase-fantome

# One snapshot, indented JSON on the screen
../.venv/bin/python -m extract classify --file data/snapshots/01.html --pretty

# One snapshot, JSON file in a folder
../.venv/bin/python -m extract classify --file data/snapshots/04.html --out out

# Anti-scraping audit (baseline and alternative threshold)
../.venv/bin/python -m extract.audit

# Tests with the coverage gate
../.venv/bin/python -m pytest --cov
```

## The twelve steps

Each step removes one obstacle. Each step has one module and one test file. Run every command from `phrase-fantome/`.

### Step 1 — Scope (`src/extract/scope.py`, `tests/test_scope.py`)

Keep only the section with id `sec-bulletin`. Reject the page if there is zero or more than one such section.

```bash
../.venv/bin/python -m extract classify --file data/snapshots/01.html --pretty
```

Expected result: `absente`.

### Step 2 — Discovery (`src/extract/discover.py`, `tests/test_discover.py`)

Find candidate blocks by metadata, not by tag name. A block is a candidate when it has `data-*` attributes, an `aria-label`, or an id that starts with `bloc-`. The code keeps the outer container and drops nested copies.

Command: none. Open `data/snapshots/05.html` in a browser and inspect one block.

### Step 3 — Metadata (`src/extract/metadata.py`, `tests/test_metadata.py`)

Read each field in a fixed order: attribute, then `aria-label`, then visible label, then block metadata. Keep the source of each value in `preuve`.

```bash
../.venv/bin/python -m extract classify --file data/examples/demo.html --pretty
```

Find `preuve` (`bloc`, `version`, `source`, `status`, `from`, `until`, `raison`) and `candidats_retenus` with `texte`.

### Step 4 — Validation (`src/extract/validate.py`, `tests/test_validate.py`)

Check in this order: source, then status, then time. The time test is `from <= observed < until`. A missing observation time is a hard failure.

```bash
../.venv/bin/python -m extract classify --file data/examples/demo.html --pretty
../.venv/bin/python -m extract classify --file data/examples/demo-source.html --pretty
```

Expected: first is `trouvée`; second is `absente` with `raison: "demonstration"`.

### Step 5 — Capture guard (`src/extract/capture.py`, `tests/test_capture.py`)

The page renews `data-capture` every 30 minutes. Read it before and after parsing. Retry up to 3 times. If it never settles, return `ambiguë` with reason `capture instable`.

```bash
../.venv/bin/python -m pytest tests/test_capture.py -v --no-cov
```

Expected: 5 passed.

### Step 6 — Normalization (`src/extract/normalize.py`, `tests/test_normalize.py`)

Join text nodes with no separator. Remove `<time>` and `info-*`. Apply Unicode NFC. Collapse spaces. Case and accents stay as they are.

Command: none. Open `data/snapshots/05.html` and inspect one block.

### Step 7 — Clock (`src/extract/clock.py`, `tests/test_clock.py`)

`P6_FIXED_NOW` fixes the clock. Two runs on the same file give the same bytes. The clock also limits page loads to one every 30 minutes.

```bash
rm -rf /tmp/p6a /tmp/p6b
../.venv/bin/python -m extract classify --file data/examples/demo.html --out /tmp/p6a > /dev/null
../.venv/bin/python -m extract classify --file data/examples/demo.html --out /tmp/p6b > /dev/null
cmp /tmp/p6a/demo-1.json /tmp/p6b/demo-1.json && echo "identical"
```

Expected: the word `identical`.

### Step 8 — Classification (`src/extract/classify.py`, `tests/test_classify.py`)

Group the blocks that passed every check by normalized text. One distinct text gives `trouvée`. None gives `absente`. Two or more gives `ambiguë`.

```bash
../.venv/bin/python -m extract classify --file data/examples/demo.html --out /tmp/p6s10 --pretty
```

Show `"etat": "trouvée"` and `"capture": "demo-1"`.

### Step 9 — Output and schema (`src/extract/emit.py`, `tests/test_schema.py`)

Every result is checked against `docs/schema.json` before it is written. The file name comes from the capture id.

```bash
../.venv/bin/python -m pytest tests/test_schema.py -v --no-cov
```

Expected: 1 passed.

### Step 10 — Command line (`src/extract/cli.py`, `tests/test_cli.py`)

Options: `--file`, `--out`, `--pretty`. Exit code 0 on success, non-zero on error.

```bash
../.venv/bin/python -m extract classify --file data/examples/demo.html --pretty
echo "exit=$?"
```

Expected: indented JSON and `exit=0`.

### Step 11 — Audit (`src/extract/audit.py`, `tests/test_audit.py`)

Allow a visit when `challenge_pass == 1`. Else block if `views_60s > 12`. Else block if `views_60s > 6` and `decoys_60s >= 2`. Else allow.

```bash
../.venv/bin/python -m extract.audit
```

Measured result: baseline FPR 10/120 = 8.3 %, TPR 27/40 = 67.5 %. Alternative FPR 20/120 = 16.7 %, TPR 31/40 = 77.5 %. An empty class returns `non défini`.

### Step 12 — Live path and limit (`src/extract/live.py`, `tests/test_live_profile.py`)

A robot browser is blocked by the site check. No bypass is added. The extension in `extension/` reads `#sec-bulletin` in your normal browser. The manual reader is `tools/live_reader.js`.

```bash
../.venv/bin/python -m extract.live --url https://essths.studrz.com/securite/phrase-fantome
```

On this machine it stops at `Cannot start Chrome: ... Invalid timezone ID: Europe/Tunis`.

## Snapshot results

| Snapshot | State | Note |
| --- | --- | --- |
| `01.html` | `absente` | no section |
| `02.html` | `trouvée` | unique official block |
| `03.html` | `absente` | the only block is archived |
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

## How to test

Full gate (from `phrase-fantome/`):

```bash
export PYTHONPATH=src
export P6_FIXED_NOW=2026-12-22T00:00:00Z
../.venv/bin/python -m pytest --cov
```

Expected: 109 passed, total coverage 93.46 %, gate 90 %.

Single test file (needs `--no-cov`, because one file cannot reach 90 %):

```bash
../.venv/bin/python -m pytest tests/test_capture.py -v --no-cov
../.venv/bin/python -m pytest tests/test_schema.py -v --no-cov
```

Determinism check:

```bash
rm -rf /tmp/p6a /tmp/p6b
../.venv/bin/python -m extract classify --file data/examples/demo.html --out /tmp/p6a > /dev/null
../.venv/bin/python -m extract classify --file data/examples/demo.html --out /tmp/p6b > /dev/null
cmp /tmp/p6a/demo-1.json /tmp/p6b/demo-1.json && echo "identical"
```

Extension checks (no browser needed):

```bash
cd phrase-fantome
node --check extension/reader.js
node --check extension/content.js
node --check extension/background.js
python3 -c "import json; json.load(open('extension/manifest.json')); print('manifest ok')"
```

## Live read

A robot browser is blocked by the site check. The project does not bypass it.

1. **Chrome extension (recommended).** Load `phrase-fantome/extension/` unpacked. It reads `#sec-bulletin` in your normal session. See its README for the steps.
2. **Paste in DevTools.** Open the page by hand, then paste `phrase-fantome/tools/live_reader.js`.
3. **Prototype with a Chrome profile.** `phrase-fantome/tools/live_profile.py` opens its own profile and asks you to log in by hand. It is blocked by the site check, and it stays as a documented limit.

## Chrome extension

Install once:

1. Open `chrome://extensions`.
2. Turn on Developer mode.
3. Click Load unpacked and select the `phrase-fantome/extension/` folder.

Use:

1. Open the P6 page in Chrome: `https://essths.studrz.com/securite/phrase-fantome`.
2. Log in and pass the verification by hand. Open Autres publications if it is shown.
3. Wait for the bulletin. The panel appears at the bottom right when the JSON is ready.
4. The JSON is copied to the clipboard. If the status says Press Copy, click Copy.

The extension saves `p6_<capture>.json` in Downloads. It makes no network call and never touches the login or the verification. Reload it from `chrome://extensions` after you change a file.

## Troubleshooting

- `Cannot start Chrome: ... Invalid timezone ID: Europe/Tunis`: known limit of the live path. Use the extension or the manual reader.
- `ModuleNotFoundError: No module named 'extract'`: set `PYTHONPATH=src`.
- Coverage failure on a single test file: add `--no-cov`.
- A page with no `#sec-bulletin` returns `absente`. That is the correct result, not an error.

## Documents

- `phrase-fantome/README.md` — the twelve steps, one obstacle per step.
- `phrase-fantome/docs/schema.md` — the JSON contract. Examples are in `phrase-fantome/tests/golden/`.
- `phrase-fantome/docs/audit.md` — the audit rule and the numbers.
- `PLAN.md` and `BRAINSTORM.md` — the plan and the notes on the blocked automatic path.

## External assistance disclosure

AI tools (Freebuff coding agent) were used to help structure the plan, write the code and draft the documents. The results were checked against the practice snapshots, the CSV and the golden files. The reader ran once on the real logged-in page in the user's browser and returned `trouvée`. The extension was loaded unpacked in the same browser and worked. No browser was available in the build sandbox, so the extension and the live scripts were not run there.
