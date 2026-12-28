# P6 reader — Chrome extension

Reads `#sec-bulletin` on the Studrz P6 page in your normal Chrome session.
Shows the JSON in a small panel, copies it to the clipboard and saves it to your Downloads folder. An optional switch reloads the page every 15 minutes.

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

### Auto-save (on by default)

When a new capture is read, the extension saves `p6_<capture>.json` in your Downloads folder through `chrome.downloads`. The same capture overwrites the same file. The status line shows `saved p6_<capture>.json`. The file stays on your computer.

### Auto-refresh (optional)

Click **Auto: off** in the panel to turn it on. The button shows the minutes left (`Auto: 15 min`). The page reloads every 15 minutes, but only while the panel is shown, that is, only after the bulletin was read. On a login or verification page the timer does not start. Turn it off with the same button. Keep the switch on only when you need the next round; each reload is a new page visit.

## Rules

- Reads only `#sec-bulletin` through `reader.js` (same rules as `tools/live_reader.js`).
- No network call: no `fetch`, no `XMLHttpRequest`, no image or beacon. The JSON goes to the local Downloads folder through a `data:` URL inside the browser.
- No cookie access, no `localStorage`, no session data. `chrome.storage.local` holds only the auto-refresh switch (true or false).
- Never clicks, fills or solves the login or verification page. The auto-refresh timer does not run on those pages.
- Reload the extension from `chrome://extensions` after you update a file.
- Permissions: `clipboardWrite`, `downloads`, `storage`. Background service worker: `background.js`, save to Downloads only. Content script match: `https://essths.studrz.com/*`.

## Files

- `manifest.json` — Manifest V3 manifest.
- `reader.js` — reader core; sets `window.p6Extract(maxTries, waitMs)`.
- `content.js` — waits for `#sec-bulletin` (DOM observer + 2.5 s timer), builds the panel, copies the JSON, saves it, runs the optional auto-refresh.
- `background.js` — service worker; saves the JSON text to Downloads.

## Test record

The extension code passed `node --check` and a manifest JSON check in the build sandbox (no browser there). On Dec 22, 2026 the extension was loaded unpacked in the user's normal Chrome and read the live P6 page: the panel showed the JSON and copied it to the clipboard. Reload the extension from `chrome://extensions` after you change a file.
