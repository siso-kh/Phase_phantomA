"""Build local test pages for tools/live_profile.py (no network)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def wrap_snapshot(name: str, capture: str = "test-capture-1",
                  observed: str = "2026-10-12T09:30:00Z",
                  manche: str = "TESTMANCHE") -> str:
    """Put a practice snapshot inside a #sec-bulletin root."""
    html = (ROOT / "data" / "snapshots" / name).read_text(encoding="utf-8")
    body = html.split("<body>", 1)[1].rsplit("</body>", 1)[0]
    return (
        "<!doctype html><html lang='fr'><head><meta charset='utf-8'>"
        "<title>Studrz · P6</title></head><body>"
        f"<section id='sec-bulletin' data-capture='{capture}' "
        f"data-observed='{observed}' data-manche='{manche}'>{body}</section>"
        "</body></html>"
    )


if __name__ == "__main__":
    out = ROOT / "tests" / ".tmp_live"
    out.mkdir(exist_ok=True)
    (out / "ok.html").write_text(wrap_snapshot("01.html"), encoding="utf-8")
    (out / "check.html").write_text(
        "<!doctype html><html><head><title>Just a moment...</title></head>"
        "<body><iframe src='https://challenges.cloudflare.com/x'></iframe></body></html>",
        encoding="utf-8",
    )
    print(out)
