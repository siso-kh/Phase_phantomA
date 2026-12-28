# P6 · La Phrase fantôme — Plan

## Strategy

One shared rule engine, two front ends:

1. **Python offline tool** (`phrase-fantome/src/extract/`) — parses snapshots `01.html`–`08.html` with BeautifulSoup.
2. **JavaScript live reader** (`phrase-fantome/tools/live_reader.js`) — pasted in DevTools on the logged-in Studrz tab. It reads only `#sec-bulletin`, using the same rules as the Python tool.

The anti-scraping audit (`phrase-fantome/src/extract/audit.py`) is separate. It reads the labeled CSV and never touches the site.

### Core design decision

**Metadata first, DOM position never.** Each snapshot is read as a flat list of candidate blocks.
Any element that carries metadata (its own `data-source` / `data-status` / `data-version`, or an
`aria-label`, or a `<b id="info-*">` label, or a `<time datetime>`) is a candidate.
Nested wrappers and formatting tags (`span`, `em`, `div`) are only text containers.
This defeats the 8 HTML layouts, the v991 decoy, the missing attributes and the boundary trap.

### Candidate model

For each block we extract:

| Field | Source (in order of trust) |
| --- | --- |
| `block` | `id` attribute, or suffix of `info-*` |
| `source` | `data-source` → label `Bulletin officiel` / `Démonstration` |
| `status` | `data-status` → label `En vigueur` / `Archive` / `Échu` |
| `version` | `data-version` → label `vNNN` |
| `from` / `until` | `data-from` / `data-until` → `<time datetime>` values |
| `text` | descendant text of the content node only (metadata excluded) |

### Text normalization

Concatenate descendant text in document order with no added separator.
Drop the metadata subtree (label `<b>`, date `<small>`/`<time>`).
Then Unicode NFC, collapse all whitespace runs to one space, trim. Case, accents, punctuation and Arabic logical order stay as-is.

### Validation pipeline (in this order)

1. `source == official` — reject `example` / `Démonstration` **before** comparing versions.
2. `status != archive` and `status != échu` (expired) — reject.
3. `from <= t_observed < until` (start inclusive, end exclusive), UTC.
   If `from` is missing, use validity start as publication time.

### Decision

- 0 valid → `absente`
- 1 valid distinct text → `trouvée` with full proof (`capture`, `manche`, `bloc`, `version`, `from`, `until`, `reason`, `rejected`)
- 2+ valid with different text → `ambiguë` with the conflicting blocks
- 2+ valid with the same normalized text → one distinct text → `trouvée`

### Output schema (same for all three states)

```json
{
  "schema": "p6.phrase-fantome/1",
  "etat": "trouvee | absente | ambigue",
  "texte": "string or null",
  "capture": "194b3709060e9bbb",
  "manche": "9685EE3B954D",
  "observed": "2026-10-12T09:30:00Z",
  "preuve": { "bloc": "B", "version": "13", "from": "...", "until": "...", "source": "official", "status": "current", "raison": "..." },
  "candidats_retenus": [ ... ],
  "rejets": [ { "bloc": "A", "raison": "archive" }, ... ],
  "notes": "..."
}
```

### Live JS reader (DevTools)

- Read `data-capture` and `data-observed` on `#sec-bulletin` before and after parsing.
- Retry if `data-capture` changed (30-minute renewal).
- Use `TreeWalker` to collect text nodes, skip metadata nodes, `text.normalize("NFC")`.
- Return the same JSON shape, printable with `copy(JSON.stringify(result, null, 2))`.

### Anti-scraping audit

Rule: allow if `challenge_pass == 1`. Else block if `views_60s > 12` or (`views_60s > 6` and `decoys_60s >= 2`). Else allow.
Metrics: FPR = blocked legitimate / all legitimate; TPR = blocked automated / all automated; `non défini` when denominator is 0.
Alternative threshold: compare e.g. burst 8 views and (4 views + 2 decoys), or a stricter 10/4. Report both and explain the trade-off.
Parse the CSV as pipe-delimited (`| ... |`) — it is a Markdown-style table, not comma-separated.

## Work phases

- **Phase 1** — Scaffold `src/`, `data/snapshots/`, `data/logs/`, `tests/`. Store the 3 snapshots + CSV received so far.
- **Phase 2** — `phrase-fantome/src/extract/` (block parser + rules) and `phrase-fantome/docs/schema.json` + one justified example per state.
- **Phase 3** — `phrase-fantome/tools/live_reader.js` (same rules in the browser).
- **Phase 4** — `phrase-fantome/src/extract/audit.py` + metrics table.
- **Phase 5** — Tests on all 8 snapshots (need `02`, `03`, `05`, `06`, `07`), README, video script.

## What is still needed

- Snapshots `02.html`, `03.html`, `05.html`, `06.html`, `07.html`.
- Confirm the 3 snapshots and CSV received match the site (they look consistent with the guide).
