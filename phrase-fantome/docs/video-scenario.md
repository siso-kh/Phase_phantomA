# Presentation scenario — P6 phrase-fantome

You speak over your own slides. Fifteen slides have one screenshot. Each slide has a short spoken text.
Eighteen slides. About 11 to 13 minutes when spoken at a calm speed.

Tick-off list for the capture session: `docs/capture-checklist.md`.

## How to take the screenshots

- Run every command from the `phrase-fantome/` folder.
- Set the fixed clock before you start: `export P6_FIXED_NOW=2026-12-22T00:00:00Z`
- The Python environment is in the repository root. From this folder, use `../.venv/bin/python`. If you made a `.venv` inside `phrase-fantome/`, drop the `../`.
- The utilities are in this folder too: `extension/` for the Chrome extension, `tools/` for `live_reader.js` and `live_profile.py`.
- Make the terminal font large. Use a dark theme. Keep the window at 1920×1080.
- Save every image in `docs/shots/`.
- Keep the mouse pointer out of the picture.
- Copy the text with `Ctrl+Shift+C` if the terminal supports it, or type it again in the slide.
- Blur any cookie, session value or personal name before you use the image.

Terminal commands used in the slides:

```bash
export PYTHONPATH=src
export P6_FIXED_NOW=2026-12-22T00:00:00Z
../.venv/bin/python -m extract classify --file data/examples/demo.html --pretty
../.venv/bin/python -m pytest --cov
../.venv/bin/python -m extract.audit
```

## Slide 1 — Title

**Capture:** none. Use a plain slide with the project name.

**Text on the slide:** P6 — phrase-fantome. Find the one valid official sentence. Audit the visits. Your name, date.

**Say:** "This is my P6 project, phrase-fantome. The goal is to find the single valid official sentence in a Studrz page. Then I check which visits are real and which are robots. The work is twelve small steps. Each step removes one obstacle."

## Slide 2 — The task and the rules

**Image:** `docs/shots/s02-page.png`. The real P6 page in Chrome. The dev tools show `li#bloc-B` inside `#sec-bulletin`.

**Text on the slide:** Only `#sec-bulletin` is in scope. No extraction service. No automatic login. Offline files or the rendered page only.

**Say:** "The page holds many blocks that look valid. Only one is official and inside its validity window. I only read the section with the id `sec-bulletin`. I do not call any third-party service. I do not log in for the robot. I work on offline files or on the page the browser already rendered."

## Slide 3 — Step 1, scope

**Image:** `docs/shots/s03-scope.png`. The command and its result:

```bash
../.venv/bin/python -m extract classify --file data/snapshots/01.html --pretty
```

Result is `absente`.

**Text on the slide:** `resolve_section()` needs exactly one `#sec-bulletin`. No section means no result.

**Say:** "First I tried to parse the whole page. That failed, because headers, menus and footer text came in. Now the code accepts the page only when there is exactly one `sec-bulletin` element. A raw snapshot has no section, so the result is `absente`. That is the correct answer, not an error."

## Slide 4 — Step 2, discovery

**Image:** `docs/shots/s04-discover.png`. `data/snapshots/05.html` in the browser, dev tools on `bloc-C`. A `div` holds the `aside` with `data-source="example"`, `data-status="current"`, `data-version="991"`, `data-from` and `data-until`. The `small` part holds `id="info-C"`, the `<time>` values, and the phrase is split by an `em` element.

**Text on the slide:** Find blocks by metadata, not by tag. `data-*`, `aria-label`, `id="bloc-…"`.

**Say:** "My next try used tag names and CSS classes. The eight snapshots use `article`, `figure`, `li`, `section`, `div` and `aside`. A tag rule misses some layouts. Now a block is a candidate when it carries `data-` attributes, an `aria-label`, or an id that starts with `bloc-`. The code keeps the outer container and drops nested copies. The result works on every layout."

## Slide 5 — Step 3, metadata

**Image:** `docs/shots/s05-metadata.webp`. The JSON output of `data/examples/demo.html`: `preuve` and `candidats_retenus`.

**Text on the slide:** Order: attribute, aria-label, visible label, block metadata. The JSON keeps the proof in `preuve`.

**Say:** "At first I read only `data-` attributes. Some blocks hide the version or the time in an `aria-label` or in a visible label. Now the code reads the fields in a fixed order and keeps where each value came from. The JSON shows the proof in `preuve`: the block, the version, the source, the status and the time window."

## Slide 6 — Step 4, validation

**Image:** `docs/shots/s06-validate.png`. Two outputs. Top: `data/examples/demo.html`, result `trouvée`. Bottom: `data/examples/demo-source.html`, result `absente` with `raison: "demonstration"` in `rejets`.

Set the two commands before the shot:

```bash
../.venv/bin/python -m extract classify --file data/examples/demo.html --pretty
../.venv/bin/python -m extract classify --file data/examples/demo-source.html --pretty
```

**Text on the slide:** Order of checks: source, then status, then time. `from <= observed < until`.

**Say:** "The order of the checks matters. The decoy block says `Démonstration`, so I reject it on the source first, before any version compare. Then I reject archived and expired blocks. Then I test the time. The start is included. The end is excluded. A missing observation time is a hard failure, not a silent pass."

## Slide 7 — Step 5, capture guard

**Image:** `docs/shots/s07-capture.png`. The capture tests pass:

```bash
../.venv/bin/python -m pytest tests/test_capture.py -v --no-cov
```

`5 passed`. `--no-cov` is needed: the project requires 90% coverage on every run, and one test file cannot reach it.

**Text on the slide:** The page renews `data-capture` every 30 minutes. Read it before and after parsing. Retry up to 3 times.

**Say:** "The page renews its capture value every thirty minutes. If the value changes while I parse, I mix two captures. Now the code reads the value before and after the parse. If it changed, it retries. If it never settles, the result is `ambiguë` with the reason `capture instable`. The test proves the retry: the value changes twice and the code still returns the settled value."

## Slide 8 — Step 6, normalization

**Image:** `docs/shots/s08-normalize.png`. `data/snapshots/05.html` with the `aside` of `bloc-C` open. The `small` part holds `id="info-C"` and the two `<time>` values. The page on the left shows the phrase `Le guichet ouvre à midi.` with `guichet` in italic (the `em` element).

**Text on the slide:** Join text nodes with no separator. Remove `<time>` and `info-*`. Apply NFC. Collapse spaces.

**Say:** "My first version joined the text with a comma. That added spaces, so two equal phrases no longer matched. Now the code joins the text nodes with no separator. It removes the time element and the metadata labels. Then it applies a Unicode form and collapses the spaces. Case and accents stay as they are. Two equal phrases now give the same text."

## Slide 9 — Step 7, clock

**Image:** `docs/shots/s09-clock.png`. The compare command and its result:

```bash
rm -rf /tmp/p6a /tmp/p6b
../.venv/bin/python -m extract classify --file data/examples/demo.html --out /tmp/p6a > /dev/null
../.venv/bin/python -m extract classify --file data/examples/demo.html --out /tmp/p6b > /dev/null
cmp /tmp/p6a/demo-1.json /tmp/p6b/demo-1.json && echo "identical"
```

The image shows the last command and `identical`.

**Text on the slide:** `P6_FIXED_NOW` fixes the clock. Two runs, same bytes.

**Say:** "The system clock made every run different. Now the clock can be fixed with a variable called `P6_FIXED_NOW`. I run the same file twice. The command `cmp` prints nothing, and the word `identical` appears. So the output is reproducible. The clock also limits page loads to one every thirty minutes."

## Slide 10 — Step 8, classification

**Image:** `docs/shots/s10-classify.png`. The JSON of the found case from `data/examples/demo.html`: `"etat": "trouvée"` and `"capture": "demo-1"`.

**Text on the slide:** One distinct text means `trouvée`. None means `absente`. Two or more means `ambiguë`.

**Say:** "This is the decision. The code takes the blocks that passed every check. It groups them by normalized text. One distinct text gives `trouvée`. No block gives `absente`. Two or more give `ambiguë`. The capture value and the round come from the section element first, then from the header."

## Slide 11 — Step 9, output and schema

**Image:** `docs/shots/s11-schema.png`. The schema test in the terminal: `1 passed`:

```bash
../.venv/bin/python -m pytest tests/test_schema.py -v --no-cov
```

**Text on the slide:** `docs/schema.json`. Validate before write. File name comes from the capture id.

**Say:** "The output must follow a contract. The contract is in `docs/schema.json`. The code checks every result against it before it writes the file. A missing reason or empty notes is rejected at that point. The file name comes from the capture id, so it is stable."

## Slide 12 — Step 10, command line

**Image:** `docs/shots/s12-cli.png`. The CLI run with `--pretty`, the indented JSON and `exit=0`:

```bash
../.venv/bin/python -m extract classify --file data/examples/demo.html --pretty
echo "exit=$?"
```

**Text on the slide:** `--file`, `--out`, `--pretty`. Exit code 0 on success.

**Say:** "The command line has three options. `--file` gives the input. `--out` writes a file. `--pretty` makes the JSON readable. The exit code is zero on success and non-zero on an error. Two runs on the same input give the same bytes."

## Slide 13 — Step 11, the audit rule

**Image:** `docs/shots/s13-audit.png`. The audit output with the two rules and the numbers:

```bash
../.venv/bin/python -m extract.audit
```

**Text on the slide:** Allow if the challenge passes. Else block if views over 12. Else block if views over 6 and 2 or more decoys. Else allow.

**Say:** "The second part of the project is the visit audit. I allow a visit when the challenge is passed. If not, I block heavy traffic: more than twelve views in one minute. I also block more than six views with two or more decoy clicks. Everything else is allowed."

## Slide 14 — Step 11, the measured trade-off

**Image:** `docs/shots/s14-metrics.png`. A crop of the two audit lines:

```
Baseline: >12 views, or >6 views + >=2 decoys 10/120 = 8.3 %      27/40 = 67.5 %
Alternative: >8 views, or >4 views + >=2 decoys 20/120 = 16.7 %   31/40 = 77.5 %
```

**Text on the slide:** Baseline: 8.3 % false alarms, 67.5 % robots caught. Alternative: 16.7 % and 77.5 %. Empty class returns `"non défini"`.

**Say:** "These are my numbers. The baseline blocks ten of one hundred and twenty real visits and catches twenty-seven of forty robots. The stricter rule catches four more robots but blocks ten more real visits. I keep the baseline, because false alarms cost more here. If a group is empty, the metric returns `non défini` and the program does not crash."

## Slide 15 — Step 12, the live path and the limit

**Image:** none. Show the slide text.

**Text on the slide:** The robot browser is blocked. No bypass added. A Chrome extension in `extension/` reads `#sec-bulletin` in the normal browser. Manual reader: `tools/live_reader.js`.

**Say:** "My last try drove Chromium with Playwright. The automated browser has no real session. The URL sends it to the login page, so `#sec-bulletin` never loads. I did not add a bypass. I documented the limit instead. A small Chrome extension does the same read inside the normal browser, with a real session."

## Slide 16 — Result

**Image:** `docs/shots/s16-tests.png`. The test summary and the coverage table:

```bash
../.venv/bin/python -m pytest --cov
```

`109 passed`, `Total coverage: 93.46%`.

**Text on the slide:** 109 tests pass. Coverage 93.46 %, gate 90 %. Determinism and schema checks pass.

**Say:** "This is the acceptance gate. One hundred and nine tests pass. Coverage on the package is ninety-three percent, above the ninety percent gate. The determinism check passes. The schema check passes on every output. All twelve obstacles are removed."

## Slide 17 — What I learned

**Image:** none. Use the slide text.

**Text on the slide:** Fixed checks in a fixed order. Fixed clock. Record the source of every value. Document the limit.

**Say:** "The order of the checks is the important part. A fixed clock makes the work reproducible. Every value must record where it came from. And when a site blocks you, you say so, you do not hide it."

## Slide 18 — Final result: the extension on the real page

**Image:** `docs/shots/s18-extension.png`. Your normal Chrome on `https://essths.studrz.com/securite/phrase-fantome`, logged in by hand, with the extension panel at the bottom right. The panel shows the JSON and the status line `saved p6_<capture>.json`. Blur any cookie, session value or personal name.

Steps for the shot:

1. Open `chrome://extensions`, turn on Developer mode, click Load unpacked, select the `extension/` folder.
2. Open the P6 page and log in by hand. Open **Autres publications** if it is shown.
3. Wait for the panel at the bottom right. It shows the JSON of `#sec-bulletin` and `saved p6_<capture>.json`.

**Text on the slide:** Real session, real page. The extension reads only `#sec-bulletin`. Same JSON as the offline program. Saved as `p6_<capture>.json` in Downloads. No network call.

**Say:** "This is the final result. I log in by hand in my normal Chrome. The extension reads the page the browser shows. It takes only the section `sec-bulletin`. It shows the same JSON as the offline program. It copies the JSON and saves the file `p6_<capture>.json` in my Downloads folder. The extension makes no network call and never touches the login or the verification. The robot browser stays blocked. The normal browser reads the real page. Thank you. I can take questions."

## Recording checklist

- Speak about twenty seconds per slide. Do not read the slide text word by word.
- Pause one second between slides.
- Show the real output. Do not type a result by hand.
- Say the step number at the start of each slide: "Step four, validation."
- For slide 18, use your own logged-in page. Blur any cookie, session value or personal name.
