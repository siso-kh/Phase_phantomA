#!/usr/bin/env python3
"""Checks for tools/live_profile.py with a fake Playwright layer (no browser).

This does NOT test a real Chrome launch. It checks the control flow: profile
safety, waiting states, one page load, reader injection, JSON output and exit
codes.
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import live_profile  # noqa: E402

live_profile.time.sleep = lambda _s: None  # no 2 s waits in tests


class FakeError(Exception):
    pass


class FakePage:
    def __init__(self, states, result):
        self.states = list(states)
        self.result = result
        self.calls = []
        self.state = "loading"
        self.scripts = []

    def goto(self, url, **kw):
        self.calls.append(("goto", url))
        return None

    def is_closed(self):
        return False

    def evaluate(self, script, *args):
        self.scripts.append(script)
        if script == live_profile.STATE_JS:
            self.state = self.states.pop(0) if len(self.states) > 1 else self.states[0]
            return self.state
        if script.strip() == "() => window.p6Extract()":
            return self.result
        return None


class FakeContext:
    def __init__(self, page):
        self.pages = [page]
        self.closed = False
        self.launch_kwargs = None

    def new_page(self):
        raise AssertionError("must reuse the first tab")

    def close(self):
        self.closed = True


@contextlib.contextmanager
def fake_playwright(page, launch_error=None):
    launched = {}

    class Chromium:
        def launch_persistent_context(self, **kw):
            if launch_error:
                raise launch_error
            launched.update(kw)
            ctx = FakeContext(page)
            ctx.launch_kwargs = kw
            launched["context"] = ctx
            return ctx

    class PW:
        chromium = Chromium()

    @contextlib.contextmanager
    def sync_playwright():
        yield PW()

    mod = types.ModuleType("playwright")
    sync_mod = types.ModuleType("playwright.sync_api")
    sync_mod.Error = FakeError
    sync_mod.sync_playwright = sync_playwright
    sys.modules["playwright"] = mod
    sys.modules["playwright.sync_api"] = sync_mod
    try:
        yield launched
    finally:
        sys.modules.pop("playwright", None)
        sys.modules.pop("playwright.sync_api", None)


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = live_profile.main(args)
    return code, out.getvalue(), err.getvalue()


EXPECTED = {
    "schema": "p6.phrase-fantome/1",
    "etat": "trouvée",
    "texte": "La page est mise à jour.",
    "preuve": {"bloc": "bloc-B", "version": "13"},
}


def test_flow_after_check_and_login():
    page = FakePage(["check", "login", "ready"], EXPECTED)
    tmp = tempfile.mkdtemp()
    with fake_playwright(page) as launched:
        code, out, err = run(["--profile-dir", tmp, "--timeout", "60", "--pretty"])
    assert code == 0, (code, err)
    assert json.loads(out) == EXPECTED
    assert "Complete it in the browser window" in err
    assert "Log in in the browser window" in err
    assert err.count("Complete it in the browser window") == 1
    assert page.calls == [("goto", live_profile.DEFAULT_URL)]
    probes, reader, call = page.scripts[:-2], page.scripts[-2], page.scripts[-1]
    assert len(probes) == 3 and all(s == live_profile.STATE_JS for s in probes)
    assert "window.p6Extract" in reader
    assert call == "() => window.p6Extract()"
    kw = launched["context"].launch_kwargs
    assert kw["headless"] is False
    assert kw["channel"] == "chrome"
    assert kw["user_data_dir"] == tmp
    assert launched["context"].closed is True


def test_timeout_on_verification_page():
    page = FakePage(["check"] * 1000, EXPECTED)
    tmp = tempfile.mkdtemp()
    with fake_playwright(page):
        code, out, err = run(["--profile-dir", tmp, "--timeout", "5"])
    assert code == 2, (code, err)
    assert out == ""
    assert "Timeout" in err and "check" in err
    assert "() => window.p6Extract()" not in page.scripts


def test_extractor_error_exit_1():
    page = FakePage(["ready"], {"error": "#sec-bulletin introuvable"})
    tmp = tempfile.mkdtemp()
    with fake_playwright(page):
        code, out, err = run(["--profile-dir", tmp, "--timeout", "5"])
    assert code == 1
    assert json.loads(out)["error"] == "#sec-bulletin introuvable"
    assert "Extractor error" in err


def test_refuses_daily_chrome_profile():
    daily = live_profile.default_chrome_roots()[0]
    code, out, err = run(["--profile-dir", str(daily), "--timeout", "5"])
    assert code == 1
    assert "daily Chrome profile" in err
    assert out == ""


def test_refuses_locked_profile():
    tmp = Path(tempfile.mkdtemp())
    (tmp / "SingletonLock").write_text("x")
    code, out, err = run(["--profile-dir", str(tmp), "--timeout", "5"])
    assert code == 1
    assert "already open" in err


def test_launch_error_is_reported():
    page = FakePage(["ready"], EXPECTED)
    tmp = tempfile.mkdtemp()
    with fake_playwright(page, launch_error=FakeError("no chrome")):
        code, out, err = run(["--profile-dir", tmp, "--timeout", "5"])
    assert code == 1
    assert "Cannot start Chrome" in err


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS {t.__name__}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"FAIL {t.__name__}: {exc!r}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
