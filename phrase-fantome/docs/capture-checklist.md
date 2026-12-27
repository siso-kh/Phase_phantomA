# Capture checklist

Tick each box when the image is saved. Run each command from the `phrase-fantome/` folder.

## Before the first shot

- [ ] Open a terminal in `phrase-fantome/`.
- [ ] Run `export PYTHONPATH=src` and `export P6_FIXED_NOW=2026-12-22T00:00:00Z`.
- [ ] Set a large font, a dark theme, and a 1920×1080 window.
- [ ] Make a folder for the images: `mkdir -p ~/Desktop/p6-shots`.

---

## s01 — Title

- [ ] No screenshot. Make a plain slide with the project name.

## s02 — The task and the rules

Command: none. Use the browser.

- [ ] Open the page with the section `sec-bulletin` visible.
- [ ] Open the dev tools on one block inside the section.
- [ ] Save `s02-page.png`.

## s03 — Step 1, scope

```bash
.venv/bin/python -m extract classify --file data/snapshots/01.html --pretty
```

- [ ] Check the result is `absente`.
- [ ] Capture the command and the result. Save `s03-scope.png`.

## s04 — Step 2, discovery

Command: none. Use the browser or the editor.

- [ ] Open `data/snapshots/05.html` in the browser and open the dev tools on a block.
- [ ] Show the `data-` attributes and the `aria-label`.
- [ ] Save `s04-discover.png`.

## s05 — Step 3, metadata

```bash
.venv/bin/python -m extract classify --file data/examples/demo.html --pretty
```

- [ ] Find the `provenance` object in the output.
- [ ] Capture the `attribute` and `aria` values. Save `s05-metadata.png`.

## s06 — Step 4, validation

```bash
.venv/bin/python -m extract classify --file data/snapshots/05.html --pretty
.venv/bin/python -m extract classify --file data/examples/demo-source.html --pretty
```

- [ ] Check the first output is `trouvée`.
- [ ] Check the second output has the reason `demonstration`.
- [ ] Put both outputs side by side and save `s06-validate.png`.

## s07 — Step 5, capture guard

```bash
.venv/bin/python -m pytest tests/test_capture.py -v
```

- [ ] Check the capture tests pass.
- [ ] Capture the passing test for the retry. Save `s07-capture.png`.

## s08 — Step 6, normalization

Command: none. Use the editor or the browser.

- [ ] Open `data/snapshots/05.html`.
- [ ] Find two blocks that hold the same phrase. One has a `time` element inside.
- [ ] Save `s08-normalize.png`.

## s09 — Step 7, clock

```bash
.venv/bin/python -m extract classify --file data/examples/demo.html --out /tmp/run1.json
.venv/bin/python -m extract classify --file data/examples/demo.html --out /tmp/run2.json
cmp /tmp/run1.json /tmp/run2.json && echo "identical"
```

- [ ] Check the word `identical` appears.
- [ ] Capture the three commands. Save `s09-clock.png`.

## s10 — Step 8, classification

```bash
.venv/bin/python -m extract classify --file data/examples/demo.html --out /tmp/s10.json
```

- [ ] Open `/tmp/s10.json`.
- [ ] Show `"statut": "trouvée"` and the capture id. Save `s10-classify.png`.

## s11 — Step 9, output and schema

```bash
.venv/bin/python -m pytest tests/test_schema.py -v
```

- [ ] Check the schema tests pass.
- [ ] Capture the result, with the file name `docs/schema.json` in view. Save `s11-schema.png`.

## s12 — Step 10, command line

```bash
.venv/bin/python -m extract classify --file data/examples/demo.html --pretty
```

- [ ] Capture the indented JSON and the exit code. Save `s12-cli.png`.

## s13 — Step 11, the audit rule

```bash
.venv/bin/python -m extract.audit
```

- [ ] Capture the rule and the table of two thresholds. Save `s13-audit.png`.

## s14 — Step 11, the measured trade-off

Command: none. Use the output of the audit command.

- [ ] Crop the two lines with FPR and TPR. Save `s14-metrics.png`.

## s15 — Step 12, the live path and the limit

```bash
.venv/bin/python -m extract.live --url https://essths.studrz.com/securite/phrase-fantome
```

Optional. It needs Playwright and a real session.

- [ ] Capture the block page, or the empty page, from the browser. Save `s15-block.png`.

## s16 — Result and acceptance gate

```bash
.venv/bin/python -m pytest --cov
```

- [ ] Check the summary shows `109 passed` and coverage `90.11%`.
- [ ] Capture the summary and the coverage table. Save `s16-tests.png`.

## s17 — What I learned

- [ ] No screenshot. Use a list of the twelve steps.

---

## Before you record

- [ ] All sixteen images are saved.
- [ ] No cookie, session value or personal name is visible.
- [ ] No mouse pointer is in the picture.
- [ ] Each slide has one image and one short text.
