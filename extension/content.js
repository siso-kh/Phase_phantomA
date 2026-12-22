/*
 * P6 · La Phrase fantôme — content script.
 *
 * Waits for #sec-bulletin, calls window.p6Extract() (reader.js), shows the
 * JSON in a small panel and copies it to the clipboard once per capture.
 *
 * Rules of engagement:
 * - reads ONLY #sec-bulletin (through reader.js);
 * - no network call (no fetch, no XMLHttpRequest, no image/beacon);
 * - no cookie access, no storage of session data;
 * - never clicks, fills or solves the login or verification page.
 */
(() => {
  "use strict";

  const HOST_ID = "p6-ext-panel";
  const POLL_MS = 2500;

  let host = null;
  let ui = null;
  let busy = false;
  let lastText = null;
  let lastCapture = null;
  let copiedCapture = null;

  function buildPanel() {
    if (host && document.documentElement.contains(host)) return;
    host = document.createElement("div");
    host.id = HOST_ID;
    host.style.cssText = "all: initial; position: fixed; right: 16px; bottom: 16px; z-index: 2147483647;";
    const shadow = host.attachShadow({ mode: "open" });

    const style = document.createElement("style");
    style.textContent = `
      .panel {
        font: 12px/1.4 ui-monospace, Menlo, Consolas, monospace;
        width: min(460px, 92vw);
        max-height: 70vh;
        display: flex; flex-direction: column;
        background: #101418; color: #e6edf3;
        border: 1px solid #2d3743; border-radius: 10px;
        box-shadow: 0 8px 28px rgba(0, 0, 0, .45);
        overflow: hidden;
      }
      .bar {
        display: flex; align-items: center; gap: 8px;
        padding: 8px 10px; background: #161c22; border-bottom: 1px solid #2d3743;
        font: 600 12px/1.3 system-ui, sans-serif;
      }
      .bar .title { flex: 1; }
      .status { color: #8fb8de; font: 400 11px/1.3 system-ui, sans-serif; }
      .ok { color: #7ee787; }
      .warn { color: #f0b72f; }
      button {
        font: 500 11px/1.2 system-ui, sans-serif;
        color: #e6edf3; background: #24303c; border: 1px solid #3a4b5c;
        border-radius: 6px; padding: 4px 8px; cursor: pointer;
      }
      button:hover { background: #2e3d4c; }
      pre {
        margin: 0; padding: 10px; overflow: auto; white-space: pre;
        font: inherit; color: #c9d7e3;
      }
    `;

    const panel = document.createElement("div");
    panel.className = "panel";

    const bar = document.createElement("div");
    bar.className = "bar";
    const title = document.createElement("span");
    title.className = "title";
    title.textContent = "P6 · La Phrase fantôme";
    const status = document.createElement("span");
    status.className = "status";
    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.textContent = "Copy";
    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.textContent = "Close";
    bar.append(title, status, copyBtn, closeBtn);

    const pre = document.createElement("pre");
    panel.append(bar, pre);
    shadow.append(style, panel);

    copyBtn.addEventListener("click", () => { copyText(pre.textContent || ""); });
    closeBtn.addEventListener("click", () => { host.remove(); });

    document.documentElement.appendChild(host);
    ui = { status, pre, copyBtn };
  }

  function setStatus(msg, cls) {
    if (!ui) return;
    ui.status.textContent = msg;
    ui.status.className = "status" + (cls ? " " + cls : "");
    ui.copyBtn.textContent = cls === "warn" ? "Copy" : "Copied";
  }

  async function copyText(text) {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(text);
        return true;
      }
    } catch (_) { /* fall through */ }
    try {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.cssText = "position: fixed; left: -9999px; top: 0;";
      (host && host.shadowRoot ? host.shadowRoot : document.body).appendChild(ta);
      ta.focus();
      ta.select();
      const ok = document.execCommand("copy");
      ta.remove();
      return ok;
    } catch (_) {
      return false;
    }
  }

  async function scan() {
    if (busy || typeof window.p6Extract !== "function") return;
    busy = true;
    try {
      const result = await window.p6Extract();
      if (!result || result.error || result.changed) return;

      const text = JSON.stringify(result, null, 2);
      if (text === lastText) return;

      buildPanel();
      lastText = text;
      ui.pre.textContent = text;

      const capture = result.capture || null;
      lastCapture = capture;
      if (capture && copiedCapture !== capture) {
        const ok = await copyText(text);
        if (ok) {
          copiedCapture = capture;
          setStatus("Copied to clipboard", "ok");
        } else {
          setStatus("Result shown. Press Copy.", "warn");
        }
      } else {
        setStatus("Result shown", "ok");
      }
    } catch (_) {
      /* page changed during read; next scan retries */
    } finally {
      busy = false;
    }
  }

  // Scan when the page changes, and on a slow timer as a fallback.
  let timer = null;
  function scheduleScan(delay) {
    clearTimeout(timer);
    timer = setTimeout(() => { scan(); }, delay);
  }

  const observer = new MutationObserver((records) => {
    if (host && records.every((r) => host.contains(r.target) || r.target === host)) return;
    scheduleScan(400);
  });
  observer.observe(document.documentElement, { childList: true, subtree: true, characterData: true, attributes: true });

  setInterval(() => { scan(); }, POLL_MS);
  scheduleScan(600);
})();
