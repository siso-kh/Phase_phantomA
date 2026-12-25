"""Optional live path: render the authenticated page with Chromium, then parse it."""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

DEFAULT_URL = "https://essths.studrz.com/securite/phrase-fantome"
PROFILE_DIR_NAME = ".profile"
INTERSTITIAL_MARKERS = (
    "just a moment",
    "attention required",
    "checking your browser",
    "verify you are human",
    "cf-challenge",
)


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def default_profile_dir() -> Path:
    return project_root() / PROFILE_DIR_NAME


def site_root(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}/"


def is_interstitial(page) -> bool:
    try:
        title = (page.title() or "").lower()
    except Exception:
        title = ""
    if any(m in title for m in INTERSTITIAL_MARKERS):
        return True
    try:
        body_text = page.inner_text("body") or ""
    except Exception:
        body_text = ""
    if len(body_text.strip()) < 500:
        return True
    try:
        if page.locator(
            'iframe[src*="challenges.cloudflare.com"], #challenge-form, '
            '#cf-challenge-running, input[type="checkbox"]'
        ).count() > 0:
            return True
    except Exception:
        pass
    try:
        sec_count = page.locator("#sec-bulletin").count()
        if sec_count == 0:
            return True
        sec_text = page.locator("#sec-bulletin").inner_text() or ""
        has_capture = page.locator("#sec-bulletin").evaluate(
            "(el) => el.hasAttribute('data-capture')"
        )
        if not sec_text.strip() and not has_capture:
            return True
    except Exception:
        return True
    return False


def wait_for_clear(page, timeout: int = 45) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not is_interstitial(page):
            return True
        time.sleep(2)
    return not is_interstitial(page)


def readiness_marker(page) -> bool:
    try:
        return bool(page.evaluate(
            "() => { const s = document.querySelector('#sec-bulletin'); "
            "if (!s) return false; "
            "return (s.textContent || '').trim().length > 0 "
            "|| s.hasAttribute('data-capture') || s.children.length > 0; }"
        ))
    except Exception:
        return False


def wait_for_ready(page, timeout: int = 45) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if readiness_marker(page):
            return True
        time.sleep(1)
    return readiness_marker(page)


def curl_probe(url: str, cookies: dict, user_agent: str) -> str | None:
    try:
        from curl_cffi import requests
    except ImportError:
        return None
    headers = [
        ("Host", url.split("/")[2]),
        ("Connection", "keep-alive"),
        ("sec-ch-ua", '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"'),
        ("sec-ch-ua-mobile", "?0"),
        ("sec-ch-ua-platform", '"Linux"'),
        ("Upgrade-Insecure-Requests", "1"),
        ("User-Agent", user_agent),
        ("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8"),
        ("Sec-Fetch-Dest", "document"),
        ("Sec-Fetch-Mode", "navigate"),
        ("Sec-Fetch-Site", "none"),
        ("Sec-Fetch-User", "?1"),
        ("Accept-Encoding", "gzip, deflate, br"),
        ("Accept-Language", "en-US,en;q=0.9"),
    ]
    try:
        resp = requests.get(
            url,
            impersonate="chrome124",
            headers=headers,
            cookies=cookies,
            timeout=20,
        )
    except Exception:
        return None
    body = resp.text or ""
    if len(body) < 1000:
        return None
    if "#sec-bulletin" not in body and "data-capture" not in body and "bloc-" not in body:
        return None
    return body


def run(url: str = DEFAULT_URL, profile_dir: Path | None = None, pretty: bool = False) -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright is not installed. Run: .venv/bin/pip install -r requirements-live.txt", file=sys.stderr)
        return 1

    profile = (profile_dir or default_profile_dir()).expanduser().resolve()
    profile.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as pw:
        try:
            context = pw.chromium.launch_persistent_context(
                user_data_dir=str(profile),
                channel="chrome",
                headless=False,
                locale="en-US",
                timezone_id="Europe/Tunis",
                viewport={"width": 1366, "height": 768},
            )
        except Exception as exc:
            print(f"Cannot start Chrome: {exc}", file=sys.stderr)
            return 1

        try:
            page = context.pages[0] if context.pages else context.new_page()

            # Real UA from the browser itself; do not override it.
            try:
                user_agent = page.evaluate("() => navigator.userAgent")
            except Exception:
                user_agent = ""

            # Fast pre-check with curl_cffi using the profile cookie jar.
            cookies = {}
            try:
                for c in context.cookies():
                    cookies[c["name"]] = c["value"]
            except Exception:
                cookies = {}

            probe_body = curl_probe(url, cookies, user_agent)
            if probe_body is not None:
                from .classify import classify_html

                result = classify_html(probe_body)
                print(json.dumps(result, ensure_ascii=False, indent=2 if pretty else None))
                return 0

            # Warm up on the site root before the deep link.
            try:
                page.goto(site_root(url), wait_until="domcontentloaded", timeout=60000)
                time.sleep(random.uniform(1.0, 3.0))
            except Exception:
                pass

            page.goto(url, wait_until="domcontentloaded", timeout=60000)

            # Interstitial handling: wait, then reload once if needed.
            if is_interstitial(page):
                if not wait_for_clear(page, 45):
                    try:
                        page.reload(wait_until="domcontentloaded", timeout=60000)
                    except Exception:
                        pass
                    wait_for_clear(page, 45)

            if not wait_for_ready(page, 45):
                print("Timeout: #sec-bulletin did not become ready.", file=sys.stderr)
                return 2

            html = page.content()
        finally:
            try:
                context.close()
            except Exception:
                pass

    try:
        from .classify import classify_html

        result = classify_html(html)
    except Exception as exc:
        print(f"Parse error: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(result, ensure_ascii=False, indent=2 if pretty else None))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Live read via Chromium and parse #sec-bulletin")
    parser.add_argument("--url", default=DEFAULT_URL, help="page to open")
    parser.add_argument("--profile-dir", type=Path, default=default_profile_dir(), help="persistent profile folder")
    parser.add_argument("--pretty", action="store_true", help="indent JSON output")
    args = parser.parse_args(argv)
    return run(args.url, args.profile_dir, args.pretty)


if __name__ == "__main__":
    raise SystemExit(main())
