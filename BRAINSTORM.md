# Brainstorm: fully automated phrase retrieval

Goal: run one command and get the P6 phrase with no manual action in the browser.

Hard limit: the live page needs a Studrz login and a browser check. The project
rules forbid automated login, automated check solving, session copying and
direct API calls. Ideas below stay inside those rules. Ideas that break them
are listed at the end and are rejected.

## Option 1 — Officially provided read access (best)

Ask the teacher or the module owner for one of these:

- A read-only endpoint or a signed export of the current bulletin.
- A dedicated account or token allowed for scripted reads.
- A weekly file (CSV, JSON or HTML) posted for the class.

Why: it is the only option with no browser, no login and no verification step.
Cost: needs the teacher's agreement. This fits the course topic: the audit
already shows how to tell scripts from students; the teacher can decide what
is allowed.

## Option 2 — Reuse the student's own browser profile

The student logs in once in a normal browser. A script then starts that same
browser with the same profile (Chrome `--user-data-dir`, or Playwright
`launch_persistent_context`) and opens the P6 page. No password is typed by the
script and no cookie file is copied.

Why: this follows the site's normal flow. It is the closest to "automatic"
without touching the login.

Limits:
- Needs one manual login when the session expires.
- The check page can still appear. The script must stop and report it, not
  solve it.
- The script is local; it still visits the site, so respect a low request rate.
- **Real test (Dec 22, 2026): Cloudflare refuses the automated browser.**
  Chrome started by Playwright is detected as a bot, even with a manual
  click on the challenge. The page DOM stays empty (`#sec-bulletin` with no
  `data-capture`). We did not add stealth tricks or solvers. This option is
  blocked by the site.

Smallest prototype: a Python script that opens the page in the persistent
profile, waits for `#sec-bulletin`, injects the same logic as
`phrase-fantome/tools/live_reader.js`, and prints the JSON.

### Option 2b — Chrome extension in the normal browser (works today)

A small Manifest V3 extension loaded unpacked in the student's normal Chrome.
The student opens the P6 page and logs in by hand. The browser makes all the
requests, so Cloudflare sees a normal browser and no automation. The extension
waits for `#sec-bulletin`, runs the same reader core, shows the JSON in a panel
and copies it to the clipboard once per capture.

Rules kept: reads only `#sec-bulletin`, no network call, no cookie access, no
click or solve on the check page. Permissions: `clipboardWrite` only.

Limit: one manual step remains: open the page (and log in when the session
expires). No DevTools, no script window, no copy-paste of the reader code.
Built in `extension/` and tested in the user's normal Chrome on Dec 22, 2026:
it showed the JSON panel and copied the result.

## Option 3 — Saved page drop folder (no extra visit)

A small helper in the student's browser saves the page HTML to a local folder
(browser "Save page" or a bookmarklet). The local extractor `phrase-fantome/src/extract/`
then handles the file, fully offline, with the full rule engine and tests.

Why: zero extra site traffic, works today, and matches the snapshot design.
Limit: one browser action per round.

## Option 4 — Site features instead of scraping

Check if Studrz offers any of these for the bulletin: e-mail notification,
RSS/Atom feed, print view, or a student export. If yes, the script reads the
feed or the mailbox instead of the protected page. No bypass needed.

Limit: to be checked on the live site; may not exist.

## Option 5 — Class channel

The official sentence can be shared by the class delegate or posted on the
course group. A script can read that channel (for example a mailbox or a chat
export) and apply the same filter and state rules.

Limit: the source is not the official page; use it only as a second check, or
with the teacher's confirmation.

## Rejected ideas (do not build)

- CAPTCHA or Cloudflare challenge solvers.
- Reading or copying cookies from the browser profile or another student.
- Sharing one session across machines.
- Rotating proxies or stealth headless browsers to hide automation.
- Calling Studrz internal APIs directly with captured tokens.

Why: each one breaks the project rules and likely the site's terms. The
course is about security; the report should show that we refused them.

## Suggested order

1. Ask the teacher for Option 1 (one message, high payoff).
2. Use Option 2b (Chrome extension) for the live demo: normal browser, no bot
   block, one click to copy the JSON.
3. Keep Option 3 as the safe fallback for the demo video.
4. Show Option 2 as a documented limit: the automated browser was blocked by
   Cloudflare, and we refused to bypass the check.
