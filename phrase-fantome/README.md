# phrase-fantome

Topic: find the single valid official sentence in a Studrz P6 snapshot and audit simulated visits.

This project is split into twelve small modules. Each module removes one obstacle that
the practice snapshots and the tests put in the way. The modules are listed below in
the order required by the instructor: each step states the approach tried, why it
fails on the first attempt, the patch applied, and the result. Obstacles are marked
`OBSTACLE` so the reader can follow the chain until the desired result.

## Install

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Optional live path:

```bash
.venv/bin/pip install -r requirements-live.txt
.venv/bin/playwright install chromium
```

## Launch commands

Classify one snapshot:

```bash
PYTHONPATH=src .venv/bin/python -m extract classify --file data/snapshots/05.html
```

Run the snapshot tests:

```bash
PYTHONPATH=src .venv/bin/python -m pytest
```

Run the anti-scraping audit:

```bash
PYTHONPATH=src .venv/bin/python -m extract.audit
```

Live read (optional):

```bash
PYTHONPATH=src .venv/bin/python -m extract.live --url https://essths.studrz.com/securite/phrase-fantome
```

## The twelve steps (instructor order)

### Step 1 — Scope (`src/extract/scope.py`)

- **Approach.** Parse the whole HTML document and treat every element as a candidate.
- **Why it fails.** Anything outside `#sec-bulletin` leaks in: headers, menus, footer metadata. A page may have zero or several `#sec-bulletin` elements, so the result is ambiguous.
- **Patch.** `resolve_section()` accepts the page only when there is exactly one element with `id="sec-bulletin"`; otherwise it returns `None`. `candidates_outside()` drops any node whose ancestor chain does not contain that section.
- **Result.** Only nodes inside `#sec-bulletin` are in scope. A raw snapshot without the wrapper classifies as `absente` because there is no section. `OBSTACLE 1 removed: scope enforced.`

### Step 2 — Discovery (`src/extract/discover.py`)

- **Approach.** Select candidate blocks by tag name, CSS class or position in the document.
- **Why it fails.** The eight snapshots use `article`, `figure`, `li`, `section`, `div` and `aside`. A tag or class rule misses some layouts and catches the v991 decoy. Nested wrappers (`span`, `em`, `div`) get counted as separate blocks.
- **Patch.** Discovery is metadata-driven: an element is a candidate when it carries `data-*` attributes, an `aria-label`, an `aria-labelledby` pointing at a known label, or an `id` starting with `bloc-`. Hits are promoted to the outermost container that holds at least twenty characters. Descendants of another candidate are dropped. Results stay in document order. A SHA-1 of the normalized text is used as the block id when no id exists.
- **Result.** Candidates are found in every layout without depending on tag or class. `OBSTACLE 2 removed: layout-independent discovery.`

### Step 3 — Metadata resolution (`src/extract/metadata.py`)

- **Approach.** Read only `data-*` attributes.
- **Why it fails.** Some blocks expose metadata only through `aria-label`, through a visible `<b id="info-*">` label, or through `<time datetime>` values. Timestamps arrive without time zones. There is no record of where a value came from.
- **Patch.** Resolution order per field: attribute first, then aria label, then visible label, then block metadata. Timestamps are parsed as aware UTC datetimes; a naive value is rejected. Each field records its origin in `provenance` (`attribute`, `aria`, `visible`, `metadata`, `time`, `none`). Unresolved fields raise a warning.
- **Result.** Every block yields a `Meta` record with source, status, version, validity window and provenance. `OBSTACLE 3 removed: metadata resolved in priority order.`

### Step 4 — Validation (`src/extract/validate.py`)

- **Approach.** Check source, status and validity window in any order.
- **Why it fails.** The v991 `Démonstration` decoy must be rejected on source *before* any version comparison. Archive and expired blocks must be rejected. The end boundary must be exclusive and the start inclusive. A missing observation time must be a hard failure, not a silent pass. Missing bounds must be reported.
- **Patch.** `evaluate()` applies the rules in this order:
  1. `source == official`; reject `example` / `Démonstration` first (`demonstration`, `non-officiel`).
  2. status is not `archive` and not `expired` (`archive`, `expiré`).
  3. `from <= observed < until` in UTC; missing observation returns `t_obs manquant`; missing bound is open.
- **Result.** Traps B1 to B7 pass: non-official source, demonstration decoy, archived block, expired status, missing bounds, not-yet-valid, end boundary excluded. `OBSTACLE 4 removed: validation order fixed.`

### Step 5 — Capture guard (`src/extract/capture.py`)

- **Approach.** Read `data-capture` once and parse.
- **Why it fails.** The page renews the capture every thirty minutes. A renewal during parsing mixes two captures and gives an inconsistent result.
- **Patch.** `guarded()` reads the capture before and after parsing. If it changed, it retries up to three times. If it never settles, it returns `ambigue` with `raison = "capture instable"`. `read_capture()` works on a tag or on an object with an `element` attribute.
- **Result.** A monkeypatched capture that changes twice still returns the settled value after two attempts (B3 retry proven). `OBSTACLE 5 removed: unstable capture handled.`

### Step 6 — Normalization (`src/extract/normalize.py`)

- **Approach.** Join descendant text with a separator and drop only `<small>`.
- **Why it fails.** A separator adds or removes spaces, so two identical phrases no longer compare equal. Metadata (`<time>`, `<b id="info-*">`, aria targets) leaks into the phrase. Whitespace and Unicode forms differ between snapshots.
- **Patch.** Concatenate descendant text nodes in document order with no added separator. Remove `<time>`, `<b id="info-*">`, aria targets and any container whose id starts with `info-`. Apply NFC and collapse every run of Unicode whitespace to one space, then trim. Case, accents, punctuation and Arabic logical order stay as-is.
- **Result.** Identical phrases collapse to one distinct text and yield `trouvée`; distinct phrases yield `ambiguë`. `OBSTACLE 6 removed: deterministic text normalization.`

### Step 7 — Clock (`src/extract/clock.py`)

- **Approach.** Use the system clock for `observed` and for page-load timing.
- **Why it fails.** System time makes output non-deterministic and tests cannot fix the observation instant. Repeated page loads may hammer the site.
- **Patch.** An injectable `_now_value` overrides the clock; `P6_FIXED_NOW` feeds `tests.fake_clock` in tests. `can_load_page()` and `record_load()` enforce a thirty-minute budget between loads.
- **Result.** Two runs with `P6_FIXED_NOW=2026-12-22T00:00:00Z` produce byte-identical JSON. `OBSTACLE 7 removed: reproducible clock.`

### Step 8 — Classification (`src/extract/classify.py`)

- **Approach.** Combine blocks using whole-document capture and observed values.
- **Why it fails.** Capture, round (`manche`) and observed time may be taken from the wrong element when `#sec-bulletin` carries `data-capture` and `data-observed`. Distinct-text counting must ignore the private `_text` key in output.
- **Patch.** Prefer `data-capture` and `data-observed` on `#sec-bulletin`, with `h1` (instantané) and `header` (manche, `<time datetime>`) as fallback. Group survivors by normalized text. Return `trouvée` for one distinct text, `absente` for none, `ambiguë` for two or more.
- **Result.** Snapshots 01 to 08 classify as specified; synthetic identical survivors collapse, conflicting survivors stay ambiguous. `OBSTACLE 8 removed: correct capture and decision.`

### Step 9 — Output and schema (`src/extract/emit.py`)

- **Approach.** Write the result without checks.
- **Why it fails.** A missing `raison` or empty `notes` slips through. The JSON may violate `docs/schema.json`. Filenames based on a random uuid are not reproducible.
- **Patch.** `require_raison()` rejects missing reasons and notes. `validate_output()` runs `jsonschema` against `docs/schema.json` when available and checks all required keys. `write_output()` names the file from the capture id.
- **Result.** Schema validation passes on every output. `OBSTACLE 9 removed: validated, reproducible output.`

### Step 10 — Command line (`src/extract/cli.py`)

- **Approach.** Print the result without stable ordering.
- **Why it fails.** Consecutive runs may differ in bytes, failing the determinism gate. Error handling is unclear.
- **Patch.** `classify_file()` validates before writing. `--out` writes one JSON file; without `--out` it prints to stdout. `--pretty` indents. Non-zero exit code on error.
- **Result.** Two consecutive CLI runs on snapshot 05 are byte-identical. `OBSTACLE 10 removed: deterministic CLI.`

### Step 11 — Anti-scraping audit (`src/extract/audit.py`)

- **Approach.** A single threshold on `views_60s`.
- **Why it fails.** The rule has two branches (views alone, or views plus decoys). A zero-denominator class must not produce `NaN` or a crash. The alternative threshold must be comparable.
- **Patch.** Exact rule: allow if `challenge_pass == 1`; otherwise block if `views_60s > 12`, or if `views_60s > 6` and `decoys_60s >= 2`; otherwise allow. `metrics()` returns `"non défini"` when a class is empty. `run()` prints baseline and alternative (8 views, 4 views plus 2 decoys) with FPR and TPR.
- **Result.** Baseline: 10/120 legitimate blocked (8.3% FPR), 27/40 automated blocked (67.5% TPR). Alternative: 20/120 (16.7% FPR), 31/40 (77.5% TPR). Both undefined cases return `"non défini"`. `OBSTACLE 11 removed: audit rule exact and safe.`

### Step 12 — Live path (`src/extract/live.py`)

- **Approach.** Drive Chromium automatically to fetch and parse the page.
- **Why it fails.** Cloudflare blocks the automated browser even with a manual click. The page DOM stays empty and `#sec-bulletin` has no `data-capture`.
- **Patch.** No bypass is added. The module documents the limit and reads only `#sec-bulletin` when a real logged-in session is available. A Chrome extension (`extension/`) performs the same read in the normal browser instead.
- **Result.** The live Chromium path requires a real logged-in session; it is unverified in this sandbox. `OBSTACLE 12 documented: automated retrieval blocked by the site.`

## Verification (acceptance gate)

- `PYTHONPATH=src pytest --cov`: 109 passed, coverage on `src/extract` = 90.11% (gate >= 90%).
- Snapshots without the `#sec-bulletin` wrapper (all eight raw files) classify as `absente` with the correct reason.
- B3 retry proven by a monkeypatched capture that changes twice.
- Both audit undefined cases return `"non défini"`.
- Two consecutive CLI runs produce byte-identical JSON.
- Schema validation passes on every output.

## Rule and measured trade-off

Allow a visit if `challenge_pass == 1`. Otherwise block if `views_60s > 12`, or if `views_60s > 6` and `decoys_60s >= 2`. Allow all other visits.

Baseline: 10/120 legitimate blocked (8.3% FPR), 27/40 automated blocked (67.5% TPR).

Alternative (8 views, 4 views + 2 decoys): 20/120 legitimate blocked (16.7% FPR), 31/40 automated blocked (77.5% TPR).

Lowering the thresholds catches 4 more automated visits but blocks 10 more legitimate visits. Use the baseline when false alarms matter more. Use the alternative when bot traffic costs more.

## Schema

See `docs/schema.md` and `docs/schema.json` for the JSON contract. Example output is in `tests/golden/`.

## Tests

```bash
PYTHONPATH=src .venv/bin/python -m pytest
```

All tests pass.

## Assistance

This project was developed with help from Freebuff, an AI coding assistant.

## Project layout

```
src/extract/     Python package (twelve modules)
data/snapshots/  practice snapshots
data/logs/       visits CSV
out/             classifier output
docs/schema.md   JSON contract
docs/audit.md    audit rule and measured numbers
extension/       Chrome extension (MV3) live reader
```
