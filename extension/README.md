# P6 reader — Chrome extension

Reads `#sec-bulletin` on the Studrz P6 page in your normal Chrome session.
Shows the JSON in a small panel and copies it to the clipboard.

## Install (once)

1. Open `chrome://extensions`.
2. Turn on **Developer mode**.
3. Click **Load unpacked** and select this `extension/` folder.

## Use

1. Open the P6 page in Chrome: `https://essths.studrz.com/securite/phrase-fantome`.
2. Log in and pass the verification by hand. Open **Autres publications** if it is shown.
3. Wait for the bulletin. The panel appears at the bottom right when the JSON is ready.
4. The JSON is copied to the clipboard automatically. If the status says `Press Copy`, click **Copy**.

A new capture (round renewal) updates the panel and copies the new JSON again.

## Rules

- Reads only `#sec-bulletin` through `reader.js` (same rules as `src/live_reader.js`).
- No network call: no `fetch`, no `XMLHttpRequest`, no image or beacon.
- No cookie, no `localStorage`, no session data.
- Never clicks, fills or solves the login or verification page.
- One permission: `clipboardWrite`. Content script match: `https://essths.studrz.com/*`.

## Files

- `manifest.json` — Manifest V3 manifest.
- `reader.js` — reader core; sets `window.p6Extract(maxTries, waitMs)`.
- `content.js` — waits for `#sec-bulletin` (DOM observer + 2.5 s timer), builds the panel, copies the JSON.

## Test record

The extension code passed `node --check` and a manifest JSON check in the build sandbox (no browser there). On Dec 22, 2026 the extension was loaded unpacked in the user's normal Chrome and read the live P6 page: the panel showed the JSON and copied it to the clipboard. Reload the extension from `chrome://extensions` after you change a file.
