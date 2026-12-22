#!/usr/bin/env python3
"""P6 · Option 2 prototype: read #sec-bulletin from a local Chrome profile.

The script opens the P6 page in a normal (headed) Chrome window, using a
dedicated persistent profile folder. It waits for #sec-bulletin, injects
src/live_reader.js and prints the JSON result.

Rules respected:
- no password is typed by the script;
- no cookie file is read or copied;
- the verification page is never clicked or solved: if it appears, the script
  asks you to complete it in the window and keeps waiting;
- one page load per run, no other request to the site.

First run: log in by hand in the opened window. The profile keeps the session,
so later runs usually need no action. A new manual login is needed when the
site session expires.

Requires: pip install -r requirements-live.txt
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

DEFAULT_URL = "https://essths.studrz.com/securite/phrase-fantome"
READER = Path(__file__).resolve().parent / "live_reader.js"
APP_DIR_NAME = "p6-chrome-profile"
LOCK_NAMES = ("SingletonLock", "lockfile")

# JS probes: only reads the page state. No click, no form fill.
STATE_JS = """
() => {
  if (document.querySelector('#sec-bulletin')) return 'ready';
  const title = (document.title || '').toLowerCase();
  const challenge = title.includes('just a moment')
    || title.includes('attention required')
    || title.includes('checking your browser')
    || !!document.querySelector(
      'iframe[src*="challenges.cloudflare.com"], #challenge-form, #cf-challenge-running'
    );
  if (challenge) return 'check';
  if (document.querySelector('input[type="password"]')) return 'login';
  return 'loading';
}
"""

MESSAGES = {
    "check": "Verification page shown. Complete it in the browser window. "
             "The script does not solve it.",
    "login": "Login page shown. Log in in the browser window by hand. "
             "The script does not type your password.",
}


def default_profile_dir() -> Path:
    """Dedicated automation profile folder (never the daily Chrome profile)."""
    env = os.environ.get("P6_PROFILE_DIR")
    if env:
        return Path(env).expanduser()
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / APP_DIR_NAME


def default_chrome_roots() -> list[Path]:
    """Daily Chrome profile roots. Chrome 136+ blocks remote debugging there."""
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        roots = [Path(base) / "Google" / "Chrome" / "User Data"]
    elif sys.platform == "darwin":
        roots = [Path.home() / "Library" / "Application Support" / "Google" / "Chrome"]
    else:
        roots = [Path.home() / ".config" / "google-chrome",
                 Path.home() / ".config" / "chromium"]
    return [p.resolve() for p in roots]


def profile_in_use(profile: Path) -> bool:
    return any((profile / name).exists() for name in LOCK_NAMES)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Open the P6 page in your Chrome profile and print the phrase JSON."
    )
    p.add_argument("--profile-dir", type=Path, default=default_profile_dir(),
                   help="persistent profile folder (default: %(default)s)")
    p.add_argument("--profile-directory", default="Default",
                   help="profile inside the folder (default: %(default)s)")
    p.add_argument("--url", default=DEFAULT_URL, help="page to open (default: %(default)s)")
    p.add_argument("--timeout", type=int, default=300,
                   help="seconds to wait for #sec-bulletin (default: %(default)s)")
    p.add_argument("--channel", default="chrome",
                   help="Chrome channel: chrome or chromium (default: %(default)s)")
    p.add_argument("--pretty", action="store_true", help="indent the JSON output")
    p.add_argument("--headless", action="store_true",
                   help="test only: run without a window (no login possible)")
    p.add_argument("--dump", metavar="FILE", default=None,
                   help="save the HTML of #sec-bulletin to FILE and exit (for diagnosis)")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    profile = args.profile_dir.expanduser().resolve()

    if profile in default_chrome_roots():
        print("Refused: this is your daily Chrome profile folder. Chrome 136+ blocks "
              "automation there, and it holds your personal data.\n"
              "Use a dedicated folder instead, for example:\n"
              "  --profile-dir ~/.config/p6-chrome-profile\n"
              "Log in by hand once in the window it opens.", file=sys.stderr)
        return 1

    if profile_in_use(profile):
        print(f"Profile {profile} is already open in another browser window. "
              "Close that window and run again.", file=sys.stderr)
        return 1

    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright is not installed. Run:\n"
              "  .venv/bin/pip install -r requirements-live.txt\n"
              "  .venv/bin/playwright install chromium", file=sys.stderr)
        return 1

    if not READER.exists():
        print(f"Missing reader: {READER}", file=sys.stderr)
        return 1

    profile.mkdir(parents=True, exist_ok=True)
    reader_js = READER.read_text(encoding="utf-8")

    with sync_playwright() as pw:
        try:
            context = pw.chromium.launch_persistent_context(
                user_data_dir=str(profile),
                channel=args.channel,
                headless=args.headless,
                no_viewport=True,
                args=[f"--profile-directory={args.profile_directory}"],
                ignore_default_args=["--enable-automation"],
            )
        except PlaywrightError as exc:
            print(f"Cannot start Chrome: {exc}", file=sys.stderr)
            print("Is Chrome installed? Try --channel chromium after "
                  "`.venv/bin/playwright install chromium`.", file=sys.stderr)
            return 1

        shown = set()
        try:
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(args.url, wait_until="domcontentloaded", timeout=60_000)

            deadline = time.monotonic() + args.timeout
            state = "loading"
            while time.monotonic() < deadline:
                if page.is_closed():
                    print("The browser window was closed before #sec-bulletin appeared.",
                          file=sys.stderr)
                    return 1
                try:
                    state = page.evaluate(STATE_JS)
                except PlaywrightError:
                    time.sleep(2)
                    continue
                if state == "ready":
                    break
                if state in MESSAGES and state not in shown:
                    print(MESSAGES[state], file=sys.stderr)
                    shown.add(state)
                time.sleep(2)
            else:
                print(f"Timeout after {args.timeout}s: #sec-bulletin did not appear "
                      f"(last state: {state}).", file=sys.stderr)
                return 2

            if args.dump:
                html = page.evaluate("() => document.querySelector('#sec-bulletin').outerHTML")
                out = Path(args.dump).expanduser()
                out.write_text(html or "", encoding="utf-8")
                print(f"Saved #sec-bulletin HTML to {out} ({len(html or '')} characters).")
                return 0

            page.evaluate(reader_js)
            result = page.evaluate("() => window.p6Extract()")
        except PlaywrightError as exc:
            print(f"Browser error: {exc}", file=sys.stderr)
            return 1
        finally:
            try:
                context.close()
            except PlaywrightError:
                pass

    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    if isinstance(result, dict) and "error" in result:
        print(f"Extractor error: {result['error']}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
