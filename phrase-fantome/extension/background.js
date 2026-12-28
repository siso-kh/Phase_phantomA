/*
 * P6 · La Phrase fantôme — background service worker.
 *
 * Only job: save a JSON text that the content script sends into the local
 * Downloads folder with chrome.downloads. No network call, no cookie access,
 * no remote code. The data URL stays inside the browser.
 */
(() => {
  "use strict";

  chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
    if (!msg || msg.type !== "p6-save") return false;
    const filename = String(msg.filename || "p6_result.json").replace(/[^A-Za-z0-9._-]/g, "_");
    const url = "data:application/json;charset=utf-8," + encodeURIComponent(String(msg.text || ""));
    chrome.downloads.download(
      { url, filename, conflictAction: "overwrite", saveAs: false },
      (id) => {
        const err = chrome.runtime.lastError ? chrome.runtime.lastError.message : null;
        sendResponse({ ok: !err && typeof id === "number", error: err });
      }
    );
    return true; // async response
  });
})();
