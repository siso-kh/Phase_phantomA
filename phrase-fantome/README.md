# phrase-fantome

P6: find the single valid official sentence in a Studrz page, then audit which visits are real and which are robots.

## Layout

```
src/extract/   Python package (scope, discover, metadata, validate, capture, normalize, clock, classify, emit, cli, audit, live)
data/          snapshots, examples, logs, schema
tests/         test suite
docs/          contract, audit note, scenario, checklist, screenshots
extension/     Chrome extension (MV3) live reader
tools/          manual DevTools reader and prototypes
```

## Run

```bash
export PYTHONPATH=src
export P6_FIXED_NOW=2026-12-22T00:00:00Z
../.venv/bin/python -m extract classify --file data/examples/demo.html --pretty
../.venv/bin/python -m pytest --cov
```

## External assistance disclosure

This work was done with the help of AI.
