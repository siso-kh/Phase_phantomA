# Schema — phrase-fantôme result contract

This document defines the JSON contract used by the extractor. Every run produces one
JSON object with the following keys.

## Contract

```json
{
  "schema": "p6.phrase-fantome/1",
  "etat": "trouvée" | "absente" | "ambiguë",
  "texte": str | null,
  "capture": str | null,
  "manche": str | null,
  "observed": str | null,
  "preuve": {
    "bloc": str, "version": str | null, "source": "official",
    "status": str, "from": str, "until": str,
    "published": str | null, "raison": str
  } | null,
  "candidats_retenus": [
    { "bloc": str | null, "version": str | null, "source": str,
      "status": str | null, "from": str, "until": str,
      "published": str | null, "texte": str }
  ],
  "rejets": [
    { "bloc": str | null, "version": str | null, "raison": str }
  ],
  "notes": str
}
```

Field meanings:

- `schema`: contract identifier, always `p6.phrase-fantome/1`.
- `etat`: outcome of the run — `trouvée` (one distinct valid phrase), `absente` (no valid candidate), or `ambiguë` (several distinct valid phrases).
- `texte`: the normalized phrase when exactly one distinct valid candidate survives; otherwise `null`.
- `capture`: identifier of the captured snapshot (from `data-capture` on `#sec-bulletin`, falling back to the `Instantané` header).
- `manche`: round identifier (from the page header).
- `observed`: observation timestamp in UTC used for validity checks.
- `preuve`: proof block for the single surviving candidate when `etat == "trouvée"`; otherwise `null`.
- `candidats_retenus`: list of surviving candidate proof blocks kept for auditability.
- `rejets`: list of rejected candidates with their rejection reason.
- `notes`: short outcome note.

## Example — `trouvée`

See `tests/golden/01.json`.

## Example — `absente`

See `tests/golden/03.json`.

## Example — `ambiguë`

See `tests/golden/04.json`.