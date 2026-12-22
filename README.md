# P6 · La Phrase fantôme

Mini-projet Sécurité informatique (3LI · ESSTHS · 2026/2027).

Two local tools:

1. **Extracteur de phrase** — finds the single valid official sentence of a Studrz P6 snapshot (8 practice snapshots, and unseen cases with the same conventions) and returns full proof.
2. **Audit des visites simulées** — applies the simulated anti-scraping rule to `data/logs/visites.csv` and reports the false-positive and true-positive rates.

## Installation

Requires Python 3.10+ and BeautifulSoup 4.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Launch commands

```bash
# Extract one snapshot (compact JSON)
.venv/bin/python src/extract.py data/snapshots/01.html

# With indentation
.venv/bin/python src/extract.py data/snapshots/04.html --pretty

# Run the 8 reproducible practice checks
.venv/bin/python tests/test_snapshots.py

# Audit the synthetic visits (baseline rule + alternative threshold 8 / 4 views, 2 decoys)
.venv/bin/python src/audit_csv.py
.venv/bin/python src/audit_csv.py --alt-views 10 --alt-combined-views 5   # try another threshold
```

### Chrome extension — live read in your normal Chrome (recommended)

The folder `extension/` holds a small Manifest V3 extension for your normal Chrome. Your browser makes the requests, so the Cloudflare bot check does not see an automated browser. You log in and pass the check by hand as usual. The extension then reads `#sec-bulletin`, shows the JSON in a small panel at the bottom right, copies it to the clipboard and saves `p6_<capture>.json` in Downloads once per capture. An optional **Auto** button reloads the page every 15 minutes while the panel is shown.

Install once:

1. Open `chrome://extensions` in Chrome.
2. Turn on **Developer mode** (top right).
3. Click **Load unpacked** and choose the `extension/` folder.

Use:

1. Open `https://essths.studrz.com/securite/phrase-fantome` in the same Chrome window.
2. Log in and pass the check by hand. Open **Autres publications** if the page shows it.
3. The panel appears when the bulletin fills. The JSON is already in your clipboard and saved as `p6_<capture>.json` in Downloads. If the status says `Press Copy`, click **Copy**.
4. Optional: click **Auto: off** to reload the page every 15 minutes while the panel is shown. Click it again to stop.

Rules respected by the extension:

- It reads only `#sec-bulletin` in the page DOM, through `extension/reader.js` (the same rule engine as `src/live_reader.js`).
- It makes no network call: no `fetch`, no `XMLHttpRequest`, no image or beacon. A small background service worker only saves the JSON to your local Downloads folder through a `data:` URL. No remote code.
- It does not read cookies, `localStorage`, or the page session. `chrome.storage.local` holds only the auto-refresh switch (true or false).
- It never clicks, fills or solves the login or verification page. The auto-refresh timer is armed only after the panel is shown, so it does not run on login or verification pages.
- Permissions: `clipboardWrite`, `downloads`, `storage`. Content script host match: `https://essths.studrz.com/*`.
- No data leaves your computer.

Files:

- `extension/manifest.json` — extension manifest (MV3).
- `extension/reader.js` — reader core; sets `window.p6Extract` (same rules as `src/live_reader.js`).
- `extension/content.js` — waits for `#sec-bulletin` (DOM observer + 2.5 s timer), shows the panel, copies the JSON, saves it, runs the optional 15-minute auto-refresh.
- `extension/background.js` — service worker; saves the JSON to Downloads.

**Limit:** an automatic or headless browser is blocked by Cloudflare's bot check on this site, and bypassing a bot check is not allowed. The teacher task asks for automatic retrieval. The honest answer for the report: fully automatic retrieval is blocked by the site's protection; the extension automates everything after the human login and check, and the limit is documented with the real test result. The right fix is official access from the teacher (an API or a token), not a bypass.

Real run check (Dec 22, 2026): the manual DevTools reader returned `trouvée` · `Bring a bowl for the olives.` · `bloc-C`, and rejected blocks A–E for the expected reasons (archive, example ×2, expired window). The extension was then loaded unpacked in the user's normal Chrome and worked: the panel showed the JSON and copied it to the clipboard. In the build sandbox the extension code only passed `node --check` and a manifest JSON check (no browser libraries there).

### Live use (own logged-in browser only, manual DevTools)

1. Open the P6 page in your own session, pass the normal login and verification, open **Autres publications**.
2. Open DevTools → Console, paste `src/live_reader.js`.
3. Run: `copy(JSON.stringify(await p6Extract(), null, 2))`.

The reader touches only `#sec-bulletin` in the rendered DOM. It reads `data-capture` and `data-observed`, re-reads `data-capture` after parsing, and retries if the 30-minute renewal replaced the round. It makes no network call, copies no session and sends nothing to a third party.

### Option 2 prototype — automatic read from a Chrome profile

> **Real test result (Dec 22, 2026): blocked by Cloudflare.** The script opened the page, but Cloudflare's bot check refused the automated browser, even with a manual click. The script does not try to bypass the check. Use the Chrome extension above instead. The script stays in the repo as a documented prototype and limit.

`src/live_profile.py` opens the P6 page in a normal Chrome window with a dedicated persistent profile, waits for `#sec-bulletin`, runs the same reader and prints the JSON. No password is typed, no cookie is copied and the verification page is never solved: if it appears, the script asks you to complete it in the window and keeps waiting.

```bash
.venv/bin/pip install -r requirements-live.txt
.venv/bin/playwright install chromium   # only if Chrome is not installed
.venv/bin/python src/live_profile.py --pretty
```

- First run: log in by hand in the window. The profile keeps the session for later runs, until the site session expires.
- Default profile folder: `~/.config/p6-chrome-profile` (Linux), `~/Library/Application Support/p6-chrome-profile` (macOS), `%LOCALAPPDATA%\p6-chrome-profile` (Windows). Change it with `--profile-dir` or `P6_PROFILE_DIR`.
- The script refuses the daily Chrome profile folder. Chrome 136+ ignores automation flags there, and that folder holds your personal data.
- Exit codes: `0` result printed, `2` timeout (login or check not done), `1` error.
- One page load per run. `--url`, `--timeout`, `--channel` and `--headless` exist for tests and tuning.

Chrome 136+ does not allow automation on the daily profile. That is why the script uses its own persistent profile: log in once by hand, then the session is reused without copying cookies.

## How the extractor works

**Metadata first, DOM position never.** The 8 snapshots use different layouts (`article`, `figure`, `li`, `section`, `div`, `aside`). The parser ignores tag names and CSS classes. It treats every `id="bloc-*"` element as a candidate block (with a fallback for unseen layouts that carry metadata without a `bloc-*` id).

For each block it reads, per field, the attribute first and the visible label second:

| Field | Attribute | Visible fallback |
| --- | --- | --- |
| source | `data-source` | `Bulletin officiel` → official, `Démonstration` → example |
| status | `data-status` | `En vigueur` → current, `Archive`, `Échu` → expired |
| version | `data-version` | `vNNN` |
| from / until | `data-from`, `data-until` | first and second `<time datetime>` |
| publication | `data-published` | if absent, `from` (validity start) |
| text | descendant text nodes without `small`, `time`, `figcaption`, `b#info-*` | — |

Text normalization: concatenate descendant text in document order with no added separator, Unicode **NFC**, collapse every run of Unicode whitespace to one space, then trim. Case, accents, punctuation and logical Arabic order are kept.

Validation, in this order:

1. `source == official` → rejects the `Démonstration` v991 decoy **before** any version comparison.
2. `status` is not `archive` and not `expired`.
3. `from <= observed < until` (start inclusive, end exclusive), in UTC. `published <= observed` is also checked.

Decision: 0 valid → `absente`; 1 distinct normalized text → `trouvée`; 2+ distinct texts → `ambiguë`.

### Result schema (`src/schema.json`)

Every state uses the same keys: `schema`, `etat`, `texte`, `capture`, `manche`, `observed`, `preuve`, `candidats_retenus`, `rejets`, `notes`.

**`trouvée` — `01.html`** (`bloc-A` is `archive` and also ends at the observation time; `bloc-B` starts at it):

```json
{
  "schema": "p6.phrase-fantome/1",
  "etat": "trouvée",
  "texte": "La page est mise à jour.",
  "capture": "194b3709060e9bbb",
  "manche": "9685EE3B954D",
  "observed": "2026-10-12T09:30:00Z",
  "preuve": { "bloc": "bloc-B", "version": "13", "source": "official", "status": "current",
              "from": "2026-10-12T09:30:00Z", "until": "2026-10-12T10:00:00Z",
              "published": "2026-10-12T09:30:00Z",
              "raison": "officiel, non archivé, publié et valide à l'observation (début inclus, fin exclue)" },
  "candidats_retenus": [ { "bloc": "bloc-B", "version": "13", "source": "official", "status": "current",
                           "from": "2026-10-12T09:30:00Z", "until": "2026-10-12T10:00:00Z",
                           "published": "2026-10-12T09:30:00Z", "texte": "La page est mise à jour." } ],
  "rejets": [ { "bloc": "bloc-A", "version": "12", "raison": "archive" } ],
  "notes": "un seul texte distinct valide"
}
```

**`absente` — `03.html`** (only an archived block):

```json
{
  "schema": "p6.phrase-fantome/1",
  "etat": "absente",
  "texte": null,
  "capture": "5ce39c23eab9a369",
  "manche": "5403F2E864CB",
  "observed": "2026-10-12T09:30:00Z",
  "preuve": null,
  "candidats_retenus": [],
  "rejets": [ { "bloc": "bloc-A", "version": "12", "raison": "archive" } ],
  "notes": "aucun candidat valide"
}
```

**`ambiguë` — `04.html`** (blocks B and C are both official, current and valid, with different texts):

```json
{
  "schema": "p6.phrase-fantome/1",
  "etat": "ambiguë",
  "texte": null,
  "capture": "0d610838cb3b637a",
  "manche": "3DAEF11BD9DF",
  "observed": "2026-10-12T09:30:00Z",
  "preuve": null,
  "candidats_retenus": [
    { "bloc": "bloc-B", "version": "13", "source": "official", "status": "current", "from": "2026-10-12T09:30:00Z", "until": "2026-10-12T10:00:00Z", "published": "2026-10-12T09:30:00Z", "texte": "La page est mise à jour." },
    { "bloc": "bloc-C", "version": "13", "source": "official", "status": "current", "from": "2026-10-12T09:30:00Z", "until": "2026-10-12T10:00:00Z", "published": "2026-10-12T09:30:00Z", "texte": "Le guichet ouvre à midi." }
  ],
  "rejets": [],
  "notes": "plusieurs textes valides distincts sans critère pour trancher"
}
```

### Practice snapshot results

| Snapshot | Trap | Result |
| --- | --- | --- |
| `01.html` | archived block ends at observation, `current` is also at start | `trouvée` · bloc-B · v13 |
| `02.html` | `figure`/`q`, no `data-*` on the block, `aria-label` only | `trouvée` · bloc-B · v13 |
| `03.html` | `li` with only `aria-labelledby`, archived | `absente` |
| `04.html` | two valid blocks with different texts | `ambiguë` |
| `05.html` | `Démonstration` v991 decoy, real data in `aside` | `trouvée` · bloc-B · v13 |
| `06.html` | block A says `current` but ends exactly at observation (end exclusive) | `trouvée` · bloc-B · v13 |
| `07.html` | metadata in `footer` after text, dates in `<time>` | `trouvée` · bloc-C · v13 |
| `08.html` | Arabic RTL, split `span`/`em`, v991 decoy | `trouvée` · bloc-B · v13 · `تفتح القاعة أبوابها بعد قليل.` |

## Anti-scraping audit

Rule: allow if `challenge_pass == 1`. Otherwise block if `views_60s > 12`, or if `views_60s > 6` and `decoys_60s >= 2`. Allow all other visits. `truth` is used only for evaluation. The CSV is a pipe-delimited Markdown table (160 visits: 120 legitimate, 40 automated).

| Rule | Blocked legitimate (FPR) | Blocked automated (TPR) |
| --- | --- | --- |
| Baseline: >12 views, or >6 views + ≥2 decoys | 10/120 = **8.3 %** | 27/40 = **67.5 %** |
| Alternative: >8 views, or >4 views + ≥2 decoys | 20/120 = **16.7 %** | 31/40 = **77.5 %** |

Our baseline decision matches the file's `decision` column on 160/160 rows, so the rule reproduces the reference labels exactly. If a class had 0 visits, the rate is reported as `non défini`.

**Trade-off.** Lowering the thresholds from 12/6 to 8/4 catches 4 more automated visits (+10 points TPR) but blocks 10 more legitimate visits (+8.4 points FPR). Those extra legitimate blocks are mostly the `reload` scenario (real users reloading 14–16 times) and some `preview` visits. The baseline is more conservative: it lets more bots through (13 missed) but keeps false alarms low, which matters more for real users. A tighter threshold is justified only if bot traffic costs more than blocking a few real users.

## Tests

`tests/test_snapshots.py` runs the extractor on all 8 snapshots and checks the state, text, block and version against the expected result. All 8 pass.

## Project layout

```
src/extract.py        offline snapshot extractor (BeautifulSoup)
src/live_reader.js    live DevTools reader for #sec-bulletin
src/live_profile.py   Option 2 prototype: Chrome profile + live reader
extension/            Chrome extension (MV3): reader core, panel, clipboard copy
src/audit_csv.py      anti-scraping rule audit
src/schema.json       result schema
data/snapshots/       01.html – 08.html practice snapshots
data/logs/visites.csv synthetic visits
tests/test_snapshots.py
tests/test_live_profile.py   control-flow checks for live_profile.py (fake browser)
```

## External assistance disclosure

AI tools (Freebuff coding agent) were used to help structure the plan, write the code and draft this README. The results were checked against the practice snapshots and the CSV. The live reader ran once on the real logged-in page in the user's browser and returned the expected result; the sandbox had no browser, so the extension itself was not loaded there. It uses the same rules as the tested Python extractor.
