# Presentation scenario — P6 phrase-fantome

You speak over your own slides. Each slide has one screenshot and a short spoken text.
Fifteen slides. About 10 to 12 minutes when spoken at a calm speed.

Tick-off list for the capture session: `docs/capture-checklist.md`.

## How to take the screenshots

- Run every command from the `phrase-fantome/` folder.
- Set the fixed clock before you start: `export P6_FIXED_NOW=2026-12-22T00:00:00Z`
- Make the terminal font large. Use a dark theme. Keep the window at 1920×1080.
- Keep the mouse pointer out of the picture.
- Copy the text with `Ctrl+Shift+C` if the terminal supports it, or type it again in the slide.
- Blur any cookie, session value or personal name before you use the image.

Terminal commands used in the slides:

```bash
export PYTHONPATH=src
export P6_FIXED_NOW=2026-12-22T00:00:00Z
.venv/bin/python -m extract classify --file data/snapshots/05.html --pretty
.venv/bin/python -m pytest --cov
.venv/bin/python -m extract.audit
```

## Slide 1 — Title

**Capture:** none. Use a plain slide with the project name.

**Text on the slide:** P6 — phrase-fantome. Find the one valid official sentence. Audit the visits. Your name, date.

**Say:** "This is my P6 project, phrase-fantome. The goal is to find the single valid official sentence in a Studrz page. Then I check which visits are real and which are robots. The work is twelve small steps. Each step removes one obstacle."

## Slide 2 — The task and the rules

**Capture:** the page in the browser, `#sec-bulletin` visible, with the browser dev tools open on one block. Name it `s02-page.png`.

**Text on the slide:** Only `#sec-bulletin` is in scope. No extraction service. No automatic login. Offline files or the rendered page only.

**Say:** "The page holds many blocks that look valid. Only one is official and inside its validity window. I only read the section with the id `sec-bulletin`. I do not call any third-party service. I do not log in for the robot. I work on offline files or on the page the browser already rendered."

## Slide 3 — Step 1, scope

**Capture:** terminal, this command and its result:

```bash
.venv/bin/python -m extract classify --file data/snapshots/01.html --pretty
```

Result is `absente`. Name it `s03-scope.png`.

**Text on the slide:** `resolve_section()` needs exactly one `#sec-bulletin`. No section means no result.

**Say:** "First I tried to parse the whole page. That failed, because headers, menus and footer text came in. Now the code accepts the page only when there is exactly one `sec-bulletin` element. A raw snapshot has no section, so the result is `absente`. That is the correct answer, not an error."

## Slide 4 — Step 2, discovery

**Capture:** dev tools on a block with `data-*` attributes and an `aria-label`. Show the attributes panel. Name it `s04-discover.png`.

**Text on the slide:** Find blocks by metadata, not by tag. `data-*`, `aria-label`, `id="bloc-…"`.

**Say:** "My next try used tag names and CSS classes. The eight snapshots use `article`, `figure`, `li`, `section`, `div` and `aside`. A tag rule misses some layouts. Now a block is a candidate when it carries `data-` attributes, an `aria-label`, or an id that starts with `bloc-`. The code keeps the outer container and drops nested copies. The result works on every layout."

## Slide 5 — Step 3, metadata

**Capture:** the JSON output with the `provenance` object open. Show `attribute` and `aria` values. Name it `s05-metadata.png`.

**Text on the slide:** Order: attribute, aria, visible label, block metadata. Every field keeps its origin in `provenance`.

**Say:** "At first I read only `data-` attributes. Some blocks hide the version or the time in an `aria-label` or in a visible label. Now the code reads the fields in a fixed order. It records where each value came from in a field called `provenance`. So the result is easy to check."

## Slide 6 — Step 4, validation

**Capture:** two JSON outputs side by side. Left: `data/snapshots/05.html` result `trouvée`. Right: the demonstration block with `raison: "demonstration"`. Name it `s06-validate.png`.

Set the two commands before the shot:

```bash
.venv/bin/python -m extract classify --file data/snapshots/05.html --pretty
.venv/bin/python -m extract classify --file data/examples/demo-source.html --pretty
```

**Text on the slide:** Order of checks: source, then status, then time. `from <= observed < until`.

**Say:** "The order of the checks matters. The decoy block says `Démonstration`, so I reject it on the source first, before any version compare. Then I reject archived and expired blocks. Then I test the time. The start is included. The end is excluded. A missing observation time is a hard failure, not a silent pass."

## Slide 7 — Step 5, capture guard

**Capture:** the terminal with the capture test passing:

```bash
.venv/bin/python -m pytest tests/test_capture.py -v
```

Name it `s07-capture.png`.

**Text on the slide:** The page renews `data-capture` every 30 minutes. Read it before and after parsing. Retry up to 3 times.

**Say:** "The page renews its capture value every thirty minutes. If the value changes while I parse, I mix two captures. Now the code reads the value before and after the parse. If it changed, it retries. If it never settles, the result is `ambiguë` with the reason `capture instable`. The test proves the retry: the value changes twice and the code still returns the settled value."

## Slide 8 — Step 6, normalization

**Capture:** two blocks that hold the same phrase. One has a `<time>` element inside. Show the text with no highlight marks. Name it `s08-normalize.png`.

**Text on the slide:** Join text nodes with no separator. Remove `<time>` and `info-*`. Apply NFC. Collapse spaces.

**Say:** "My first version joined the text with a comma. That added spaces, so two equal phrases no longer matched. Now the code joins the text nodes with no separator. It removes the time element and the metadata labels. Then it applies a Unicode form and collapses the spaces. Case and accents stay as they are. Two equal phrases now give the same text."

## Slide 9 — Step 7, clock

**Capture:** run the classify command twice into two files, then compare them:

```bash
.venv/bin/python -m extract classify --file data/examples/demo.html --out /tmp/run1.json
.venv/bin/python -m extract classify --file data/examples/demo.html --out /tmp/run2.json
cmp /tmp/run1.json /tmp/run2.json && echo "identical"
```

Name it `s09-clock.png`.

**Text on the slide:** `P6_FIXED_NOW` fixes the clock. Two runs, same bytes.

**Say:** "The system clock made every run different. Now the clock can be fixed with a variable called `P6_FIXED_NOW`. I run the same file twice. The command `cmp` prints nothing, and the word `identical` appears. So the output is reproducible. The clock also limits page loads to one every thirty minutes."

## Slide 10 — Step 8, classification

**Capture:** the JSON of a found case, with `"statut": "trouvée"` and the capture id visible. Name it `s10-classify.png`.

**Text on the slide:** One distinct text means `trouvée`. None means `absente`. Two or more means `ambiguë`.

**Say:** "This is the decision. The code takes the blocks that passed every check. It groups them by normalized text. One distinct text gives `trouvée`. No block gives `absente`. Two or more give `ambiguë`. The capture value and the round come from the section element first, then from the header."

## Slide 11 — Step 9, output and schema

**Capture:** the schema check in the terminal, with the file name and no error. Name it `s11-schema.png`.

**Text on the slide:** `docs/schema.json`. Validate before write. File name comes from the capture id.

**Say:** "The output must follow a contract. The contract is in `docs/schema.json`. The code checks every result against it before it writes the file. A missing reason or empty notes is rejected at that point. The file name comes from the capture id, so it is stable."

## Slide 12 — Step 10, command line

**Capture:** the CLI run with `--pretty`, indented JSON on screen. Name it `s12-cli.png`.

**Text on the slide:** `--file`, `--out`, `--pretty`. Exit code 0 on success.

**Say:** "The command line has three options. `--file` gives the input. `--out` writes a file. `--pretty` makes the JSON readable. The exit code is zero on success and non-zero on an error. Two runs on the same input give the same bytes."

## Slide 13 — Step 11, the audit rule

**Capture:** the audit output with the table of two rules and the numbers. Name it `s13-audit.png`.

```bash
.venv/bin/python -m extract.audit
```

**Text on the slide:** Allow if the challenge passes. Else block if views over 12. Else block if views over 6 and 2 or more decoys. Else allow.

**Say:** "The second part of the project is the visit audit. I allow a visit when the challenge is passed. If not, I block heavy traffic: more than twelve views in one minute. I also block more than six views with two or more decoy clicks. Everything else is allowed."

## Slide 14 — Step 11, the measured trade-off

**Capture:** the same audit output, cropped on the two lines with FPR and TPR. Name it `s14-metrics.png`.

**Text on the slide:** Baseline: 8.3 % false alarms, 67.5 % robots caught. Alternative: 16.7 % and 77.5 %. Empty class returns `"non défini"`.

**Say:** "These are my numbers. The baseline blocks ten of one hundred and twenty real visits and catches twenty-seven of forty robots. The stricter rule catches four more robots but blocks ten more real visits. I keep the baseline, because false alarms cost more here. If a group is empty, the metric returns `non défini` and the program does not crash."

## Slide 15 — Step 12, the live path and the limit

**Capture:** the browser with the Cloudflare block page. Name it `s15-block.png`.

**Text on the slide:** The robot browser is blocked. No bypass added. A Chrome extension reads `#sec-bulletin` in the normal browser.

**Say:** "My last try drove Chromium with Playwright. Cloudflare blocked it, even with a manual click. The page stayed empty. I did not add a bypass. I documented the limit instead. A small Chrome extension does the same read inside the normal browser, with a real session."

## Slide 16 — Result

**Capture:** the test summary:

```bash
.venv/bin/python -m pytest --cov
```

Name it `s16-tests.png`. Show `109 passed` and `90.11 %` for `src/extract`.

**Text on the slide:** 109 tests pass. Coverage 90.11 %, gate 90 %. Determinism and schema checks pass.

**Say:** "This is the acceptance gate. One hundred and nine tests pass. Coverage on the package is ninety point one one percent, above the ninety percent gate. The determinism check passes. The schema check passes on every output. All twelve obstacles are removed."

## Slide 17 — What I learned

**Capture:** none, or a small list of the twelve modules.

**Text on the slide:** Fixed checks in a fixed order. Fixed clock. Record the source of every value. Document the limit.

**Say:** "To close: the order of the checks is the important part. A fixed clock makes the work reproducible. Every value must record where it came from. And when a site blocks you, you say so, you do not hide it. Thank you. I can take questions."

## Recording checklist

- Speak about twenty seconds per slide. Do not read the slide text word by word.
- Pause one second between slides.
- Show the real output. Do not type a result by hand.
- Say the step number at the start of each slide: "Step four, validation."
- Total target: 10 to 12 minutes.
