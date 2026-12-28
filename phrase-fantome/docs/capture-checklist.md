# Capture checklist

Tick each box when the image is saved. Run each command from the `phrase-fantome/` folder.

## Before the first shot

- [ ] Open a terminal in `phrase-fantome/`.
- [ ] Run `export PYTHONPATH=src` and `export P6_FIXED_NOW=2026-12-22T00:00:00Z`.
- [ ] Use the Python environment in the repository root: `../.venv/bin/python`. If you made a `.venv` inside `phrase-fantome/`, drop the `../`.
- [ ] Check the utilities are in this folder: `extension/` (Chrome extension) and `tools/` (manual reader and prototype).
- [ ] Set a large font, a dark theme, and a 1920×1080 window.
- [ ] Save every image in the folder `docs/shots/`. It already holds the 14 images for slides 2 to 14 and 16.

---

## s01 — Title

- [ ] No screenshot. Make a plain slide with the project name.

## s02 — The task and the rules

Command: none. Use the browser.

- [x] Open the page with the section `sec-bulletin` visible.
- [x] Open the dev tools on one block inside the section.
- [x] Save `s02-page.png` in `docs/shots/`.

## s03 — Step 1, scope

```bash
../.venv/bin/python -m extract classify --file data/snapshots/01.html --pretty
```

- [x] Check the result is `absente`.
- [x] Capture the command and the result. Save `s03-scope.png` in `docs/shots/`.

## s04 — Step 2, discovery

Command: none. Use the browser or the editor.

- [x] Open `data/snapshots/05.html` in the browser and open the dev tools on a block.
- [x] Show the `data-` attributes and the `aria-label`.
- [x] Save `s04-discover.png` in `docs/shots/`.

## s05 — Step 3, metadata

```bash
../.venv/bin/python -m extract classify --file data/examples/demo.html --pretty
```

- [x] Find the `preuve` object in the output: `bloc`, `version`, `source`, `status`, `from`, `until`, `raison`.
- [x] Show `candidats_retenus` with the `texte` field. Save `s05-metadata.png` in `docs/shots/` (the file is `s05-metadata.webp`).

## s06 — Step 4, validation

```bash
../.venv/bin/python -m extract classify --file data/examples/demo.html --pretty
../.venv/bin/python -m extract classify --file data/examples/demo-source.html --pretty
```

- [x] Check the first output is `trouvée`.
- [x] Check the second output has the reason `demonstration`.
- [x] Put both outputs side by side and save `s06-validate.png` in `docs/shots/`.

## s07 — Step 5, capture guard

```bash
../.venv/bin/python -m pytest tests/test_capture.py -v --no-cov
```

- [x] Check the capture tests pass. `--no-cov` is needed because the project requires 90% coverage on every run, and one test file cannot reach it.
- [x] Capture the passing test for the retry. Save `s07-capture.png` in `docs/shots/`.

## s08 — Step 6, normalization

Command: none. Use the editor or the browser.

- [x] Open `data/snapshots/05.html`.
- [x] Show one block: the `small` part holds the `time` values, and the phrase is split by an `em` element.
- [x] Save `s08-normalize.png` in `docs/shots/`.

## s09 — Step 7, clock

```bash
rm -rf /tmp/p6a /tmp/p6b
../.venv/bin/python -m extract classify --file data/examples/demo.html --out /tmp/p6a > /dev/null
../.venv/bin/python -m extract classify --file data/examples/demo.html --out /tmp/p6b > /dev/null
cmp /tmp/p6a/demo-1.json /tmp/p6b/demo-1.json && echo "identical"
```

- [x] Check the word `identical` appears.
- [x] Capture the last command and its output. Save `s09-clock.png` in `docs/shots/`.

## s10 — Step 8, classification

```bash
../.venv/bin/python -m extract classify --file data/examples/demo.html --out /tmp/p6s10 --pretty
```

- [x] Open `/tmp/p6s10/demo-1.json`, or read the printed output.
- [x] Show `"etat": "trouvée"` and `"capture": "demo-1"`. Save `s10-classify.png` in `docs/shots/`.

## s11 — Step 9, output and schema

```bash
../.venv/bin/python -m pytest tests/test_schema.py -v --no-cov
```

- [x] Check the schema tests pass (`1 passed`).
- [x] Capture the result. Save `s11-schema.png` in `docs/shots/`.

## s12 — Step 10, command line

```bash
../.venv/bin/python -m extract classify --file data/examples/demo.html --pretty
echo "exit=$?"
```

- [x] Capture the indented JSON and the exit code `exit=0`. Save `s12-cli.png` in `docs/shots/`.

## s13 — Step 11, the audit rule

```bash
../.venv/bin/python -m extract.audit
```

- [x] Capture the rule and the table of two thresholds. Save `s13-audit.png` in `docs/shots/`.

## s14 — Step 11, the measured trade-off

Command: none. Use the output of the audit command.

- [x] Crop the two lines with FPR and TPR. Save `s14-metrics.png` in `docs/shots/`.

## s15 — Step 12, the live path and the limit

No screenshot. Show the slide text.

The command `../.venv/bin/python -m extract.live --url https://essths.studrz.com/securite/phrase-fantome` is optional. It needs Playwright and a saved session in `.profile/`. On this machine it stops at `Cannot start Chrome: ... Invalid timezone ID: Europe/Tunis`.
- [ ] If you show the workaround, open `extension/` in the browser (`chrome://extensions`, Load unpacked). The manual reader is `tools/live_reader.js`.

## s16 — Result and acceptance gate

```bash
../.venv/bin/python -m pytest --cov
```

- [x] Check the summary shows `109 passed` and coverage `93.46%`.
- [x] Capture the summary and the coverage table. Save `s16-tests.png` in `docs/shots/`.

## s17 — What I learned

- [ ] No screenshot. Use the slide text.

## s18 — Final result: the extension on the real page

Command: none. Use your normal Chrome with your own session.

- [ ] Open `chrome://extensions`, turn on Developer mode, click Load unpacked, select the `extension/` folder.
- [ ] Open `https://essths.studrz.com/securite/phrase-fantome` and log in by hand. Open **Autres publications** if it is shown.
- [ ] Wait for the panel at the bottom right. Check it shows the JSON and `saved p6_<capture>.json`.
- [ ] Capture the page with the panel. Blur any cookie, session value or personal name. Save `s18-extension.png` in `docs/shots/`.

---

## Before you record

- [ ] All fifteen images are saved in `docs/shots/`. Slides 1, 15 and 17 need no image.
- [ ] No cookie, session value or personal name is visible.
- [ ] No mouse pointer is in the picture.
- [ ] Each slide has one image and one short text.
