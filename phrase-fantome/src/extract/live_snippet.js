(function () {
  "use strict";

  const root = document.querySelector("#sec-bulletin");
  if (!root) {
    console.error("p6: #sec-bulletin not found");
    return;
  }

  const META_ATTRS = [
    "data-source", "data-status", "data-version", "data-from",
    "data-until", "aria-label", "aria-labelledby"
  ];
  const ALLOWED_TAGS = new Set([
    "article", "figure", "li", "div", "section", "blockquote", "p"
  ]);

  function isMetadataCarrier(el) {
    if (!el || el.nodeType !== 1) return false;
    const tag = (el.tagName || "").toLowerCase();
    if (tag === "script" || tag === "style" || tag === "template" || tag === "time") return true;
    if (el.hasAttribute("aria-label")) return true;
    for (let i = 0; i < el.attributes.length; i++) {
      const name = el.attributes[i].name;
      if (name === "aria-label" || name.startsWith("data-")) return true;
    }
    return false;
  }

  function normalizeText(node) {
    const parts = [];
    const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT, {
      acceptNode: function (tn) {
        let p = tn.parentNode;
        while (p && p !== node) {
          if (isMetadataCarrier(p)) return NodeFilter.FILTER_REJECT;
          p = p.parentNode;
        }
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    while (walker.nextNode()) parts.push(walker.currentNode.nodeValue);
    let raw = parts.join("");
    try { raw = raw.normalize("NFC"); } catch (e) {}
    raw = raw.replace(/\s+/g, " ").trim();
    return raw;
  }

  function blockText(el) {
    const clone = el.cloneNode(true);
    clone.querySelectorAll("small, time, figcaption").forEach(function (n) { n.remove(); });
    clone.querySelectorAll("b").forEach(function (b) {
      if (/^info-/i.test(b.id || "")) b.remove();
    });
    return normalizeText(clone);
  }

  function metadataKeys(el) {
    const keys = new Set();
    const nodes = [el].concat(Array.from(el.querySelectorAll("*")));
    for (const n of nodes) {
      for (const a of META_ATTRS) {
        if (n.hasAttribute(a)) keys.add(a);
      }
    }
    const hasInfo = Array.from(el.querySelectorAll("b")).some(function (b) {
      return /^info-/i.test(b.id || "");
    });
    if (hasInfo) keys.add("info");
    if (el.querySelector("time[datetime]")) keys.add("time");
    return Array.from(keys);
  }

  function hasMetadataSignal(el) {
    return metadataKeys(el).length > 0;
  }

  function realText(el) {
    const parts = [];
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, {
      acceptNode: function (tn) {
        let p = tn.parentNode;
        while (p && p !== el) {
          const tag = (p.tagName || "").toLowerCase();
          if (tag === "small" || tag === "time" || tag === "figcaption") return NodeFilter.FILTER_REJECT;
          if (tag === "b" && /^info-/i.test(p.id || "")) return NodeFilter.FILTER_REJECT;
          if (isMetadataCarrier(p)) return NodeFilter.FILTER_REJECT;
          p = p.parentNode;
        }
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    while (walker.nextNode()) parts.push(walker.currentNode.nodeValue);
    return parts.join("").trim().length > 0;
  }

  function findWithAttr(el, name) {
    if (el.hasAttribute(name)) return el;
    const nodes = el.querySelectorAll("*");
    for (const n of nodes) {
      if (n.hasAttribute(name)) return n;
    }
    return null;
  }

  function findInfoB(el) {
    const bs = el.querySelectorAll("b");
    for (const b of bs) {
      if (/^info-/i.test(b.id || "")) return b;
    }
    return null;
  }

  function attrFromSubtree(el, name) {
    const n = findWithAttr(el, name);
    if (!n) return null;
    const v = n.getAttribute(name);
    return v == null ? null : String(v).trim();
  }

  function parseLabel(label) {
    const out = {};
    if (!label) return out;
    const parts = String(label).split("·").map(function (p) { return p.trim(); }).filter(Boolean);
    for (const part of parts) {
      const key = part.replace(/\s+/g, " ").trim().toLowerCase();
      if (!out.source && (key === "bulletin officiel" || key === "official" || key === "officiel")) out.source = "official";
      if (!out.source && (key === "démonstration" || key === "demonstration" || key === "example" || key === "exemple" || key === "demo")) out.source = "example";
      if (!out.status && (key === "en vigueur" || key === "current" || key === "valide")) out.status = "current";
      if (!out.status && (key === "archive" || key === "archivé" || key === "archived")) out.status = "archive";
      if (!out.status && (key === "échu" || key === "echu" || key === "expired" || key === "expire" || key === "expiré")) out.status = "expired";
      const m = part.trim().match(/^v(\d+)$/i);
      if (m && !out.version) out.version = m[1];
    }
    return out;
  }

  function mapSource(v) {
    if (v == null) return null;
    const s = String(v).trim();
    if (!s) return null;
    const key = s.replace(/\s+/g, " ").trim().toLowerCase();
    if (key === "bulletin officiel" || key === "official" || key === "officiel") return "official";
    if (key === "démonstration" || key === "demonstration" || key === "example" || key === "exemple" || key === "demo") return "example";
    if (s === "official" || s === "example") return s;
    return s;
  }

  function mapStatus(v) {
    if (v == null) return null;
    const s = String(v).trim();
    if (!s) return null;
    const key = s.replace(/\s+/g, " ").trim().toLowerCase();
    if (key === "en vigueur" || key === "current" || key === "valide") return "current";
    if (key === "archive" || key === "archivé" || key === "archived") return "archive";
    if (key === "échu" || key === "echu" || key === "expired" || key === "expire" || key === "expiré") return "expired";
    if (s === "current" || s === "archive" || s === "expired") return s;
    return s;
  }

  function parseUtc(v) {
    if (v == null) return null;
    if (v instanceof Date) return v;
    let s = String(v).trim();
    if (!s) return null;
    if (/[Zz]$/.test(s)) s = s.slice(0, -1) + "+00:00";
    s = s.replace(" ", "T");
    const ms = Date.parse(s);
    if (isNaN(ms)) return null;
    return new Date(ms);
  }

  function cssEscape(v) {
    if (window.CSS && typeof window.CSS.escape === "function") return window.CSS.escape(v);
    return String(v).replace(/[^a-zA-Z0-9_\-]/g, "\\$&");
  }

  function ariaText(el) {
    if (el.hasAttribute("aria-label")) {
      const v = el.getAttribute("aria-label");
      if (v) return String(v).trim();
    }
    if (el.hasAttribute("aria-labelledby")) {
      const raw = el.getAttribute("aria-labelledby");
      const ids = String(raw).split(/\s+/).filter(Boolean);
      for (const id of ids) {
        let target = null;
        try { target = root.querySelector("#" + cssEscape(id)); } catch (e) { target = null; }
        if (target) {
          const t = (target.textContent || "").trim();
          if (t) return t;
        }
      }
    }
    return null;
  }

  function visibleLabel(el) {
    const b = findInfoB(el);
    if (b) {
      const t = (b.textContent || "").trim();
      if (t) return t;
    }
    return null;
  }

  function collectTimestamps(el) {
    const vals = [];
    el.querySelectorAll("time[datetime]").forEach(function (t) {
      const v = t.getAttribute("datetime");
      if (v) vals.push(String(v).trim());
    });
    const text = el.textContent || "";
    const re = /\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?/g;
    let m;
    while ((m = re.exec(text)) !== null) vals.push(m[0].trim());
    const seen = new Set();
    const unique = [];
    for (const v of vals) {
      if (!seen.has(v)) { seen.add(v); unique.push(v); }
    }
    const out = [];
    for (const v of unique) {
      const dt = parseUtc(v);
      if (dt) out.push(dt);
    }
    return out;
  }

  function parseMetadata(el) {
    const meta = { keys: metadataKeys(el) };
    for (const a of META_ATTRS) {
      const v = attrFromSubtree(el, a);
      if (v != null) meta[a] = v;
    }
    const infoB = findInfoB(el);
    if (infoB) {
      const t = (infoB.textContent || "").trim();
      if (t) meta.info = t;
    }
    const times = Array.from(el.querySelectorAll("time[datetime]"))
      .map(function (t) { return String(t.getAttribute("datetime")).trim(); })
      .filter(Boolean);
    const seen = new Set();
    const uniqueTimes = [];
    for (const t of times) {
      if (!seen.has(t)) { seen.add(t); uniqueTimes.push(t); }
    }
    if (uniqueTimes.length) meta.times = uniqueTimes;
    if (meta["data-source"]) meta.source = meta["data-source"];
    if (meta["data-status"]) meta.status = meta["data-status"];
    if (meta["data-version"]) meta.version = meta["data-version"];
    if (meta["data-from"]) meta.from = meta["data-from"];
    else if (uniqueTimes.length) meta.from = uniqueTimes[0];
    if (meta["data-until"]) meta.until = meta["data-until"];
    else if (uniqueTimes.length >= 2) meta.until = uniqueTimes[1];
    return meta;
  }

  function resolveMeta(blockEl, meta) {
    meta = meta || {};
    let source = null;
    if (blockEl.hasAttribute("data-source")) source = mapSource(blockEl.getAttribute("data-source"));
    else if (meta["data-source"]) source = mapSource(meta["data-source"]);
    else if (meta.source) source = mapSource(meta.source);

    let status = null;
    if (blockEl.hasAttribute("data-status")) status = mapStatus(blockEl.getAttribute("data-status"));
    else if (meta["data-status"]) status = mapStatus(meta["data-status"]);
    else if (meta.status) status = mapStatus(meta.status);

    let version = null;
    if (blockEl.hasAttribute("data-version")) {
      const v = blockEl.getAttribute("data-version");
      if (v != null && String(v).trim() !== "") version = String(v).trim();
    } else if (meta["data-version"]) {
      const v = meta["data-version"];
      if (v != null && String(v).trim() !== "") version = String(v).trim();
    } else if (meta.version) {
      const v = meta.version;
      if (v != null && String(v).trim() !== "") version = String(v).trim();
    }

    const aria = ariaText(blockEl);
    const visible = visibleLabel(blockEl);

    if (source == null && aria) {
      const p = parseLabel(aria);
      if (p.source) source = p.source;
    }
    if (status == null && aria) {
      const p = parseLabel(aria);
      if (p.status) status = p.status;
    }
    if (version == null && aria) {
      const p = parseLabel(aria);
      if (p.version) version = p.version;
    }

    if (source == null && visible) {
      const p = parseLabel(visible);
      if (p.source) source = p.source;
    }
    if (status == null && visible) {
      const p = parseLabel(visible);
      if (p.status) status = p.status;
    }
    if (version == null && visible) {
      const p = parseLabel(visible);
      if (p.version) version = p.version;
    }

    let label = aria || visible || (meta.info ? String(meta.info).trim() : null);

    if (source == null && meta.info) {
      const p = parseLabel(String(meta.info));
      if (p.source) source = p.source;
    }
    if (status == null && meta.info) {
      const p = parseLabel(String(meta.info));
      if (p.status) status = p.status;
    }
    if (version == null && meta.info) {
      const p = parseLabel(String(meta.info));
      if (p.version) version = p.version;
    }

    let fromAttr = blockEl.hasAttribute("data-from") ? blockEl.getAttribute("data-from") : null;
    if (fromAttr == null && meta["data-from"]) fromAttr = meta["data-from"];
    if (fromAttr == null && meta.from) fromAttr = meta.from;
    let untilAttr = blockEl.hasAttribute("data-until") ? blockEl.getAttribute("data-until") : null;
    if (untilAttr == null && meta["data-until"]) untilAttr = meta["data-until"];
    if (untilAttr == null && meta.until) untilAttr = meta.until;

    const timestamps = collectTimestamps(blockEl);
    let valideDe = fromAttr ? parseUtc(fromAttr) : null;
    let valideJusqua = untilAttr ? parseUtc(untilAttr) : null;
    if (valideDe == null && timestamps.length) valideDe = timestamps[0];
    if (valideJusqua == null && timestamps.length >= 2) valideJusqua = timestamps[1];
    if (valideDe == null && meta.from) valideDe = parseUtc(meta.from);
    if (valideDe == null && meta.times && meta.times.length) valideDe = parseUtc(meta.times[0]);
    if (valideJusqua == null && meta.until) valideJusqua = parseUtc(meta.until);
    if (valideJusqua == null && meta.times && meta.times.length >= 2) valideJusqua = parseUtc(meta.times[1]);

    const ids = [];
    if (blockEl.id) ids.push(blockEl.id);
    const infoB = findInfoB(blockEl);
    if (infoB && infoB.id && ids.indexOf(infoB.id) === -1) ids.push(infoB.id);
    if (blockEl.hasAttribute("aria-labelledby")) {
      String(blockEl.getAttribute("aria-labelledby")).split(/\s+/).filter(Boolean).forEach(function (t) {
        if (ids.indexOf(t) === -1) ids.push(t);
      });
    }

    return {
      source: source,
      status: status,
      version: version,
      valide_de: valideDe,
      valide_jusqua: valideJusqua,
      label: label,
      ids: ids
    };
  }

  function evaluate(meta, observed) {
    const label = meta.label ? String(meta.label) : "";
    const low = label.toLowerCase();
    const source = meta.source;
    const status = meta.status;

    const isDemo = source === "example" || low.indexOf("démonstration") !== -1 || low.indexOf("demonstration") !== -1;
    if (isDemo) return [false, "demonstration"];

    const isOfficial = source === "official" || low.indexOf("bulletin officiel") !== -1;
    if (!isOfficial) return [false, "non-officiel"];

    const isArchived = status === "archive" || low.indexOf("archive") !== -1;
    if (isArchived) return [false, "archive"];

    let de = meta.valide_de;
    let ju = meta.valide_jusqua;
    if (typeof de === "string") de = parseUtc(de);
    if (typeof ju === "string") ju = parseUtc(ju);
    if (!de || !ju) return [false, "bornes-incompletes"];
    if (de.getTime() >= ju.getTime()) return [false, "fenetre-invalide"];

    let obs = observed;
    if (typeof obs === "string") obs = parseUtc(obs);
    if (!(obs instanceof Date) || isNaN(obs.getTime())) return [false, "fenetre-invalide"];
    if (obs.getTime() < de.getTime()) return [false, "pas-encore-valide"];
    if (!(obs.getTime() < ju.getTime())) return [false, "expire"];
    return [true, "valide"];
  }

  function fmtDt(v) {
    if (!v) return null;
    let d = v;
    if (typeof v === "string") d = parseUtc(v);
    if (!(d instanceof Date) || isNaN(d.getTime())) return null;
    return d.toISOString().replace(/\.\d{3}Z$/, "Z");
  }

  function getCapture() {
    const v = root.getAttribute("data-capture");
    return v == null ? null : String(v);
  }

  function getMancheObserved() {
    let capture = getCapture();
    let manche = null;
    let observedRaw = null;
    const h1 = root.querySelector("h1");
    if (h1) {
      const m = (h1.textContent || "").match(/instantan[ée]\s+([0-9a-f]+)/i);
      if (m) capture = m[1];
    }
    const header = root.querySelector("header");
    if (header) {
      const m = (header.textContent || "").match(/manche\s+([0-9A-Za-z]+)/i);
      if (m) manche = m[1];
      const t = header.querySelector("time[datetime]");
      if (t) observedRaw = String(t.getAttribute("datetime")).trim();
    }
    return { capture: capture, manche: manche, observedRaw: observedRaw };
  }

  function discoverCandidates() {
    const allEls = Array.from(root.querySelectorAll("*"));
    const raw = [];
    const seen = new Set();
    for (const el of allEls) {
      const tag = (el.tagName || "").toLowerCase();
      if (!ALLOWED_TAGS.has(tag)) continue;
      if (tag === "p") {
        const parent = el.parentElement;
        const siblings = parent ? Array.from(parent.children).filter(function (c) { return c !== el; }) : [];
        if (!siblings.length) continue;
      }
      if (!realText(el)) continue;
      let signal = hasMetadataSignal(el);
      if (tag === "p") {
        const parent = el.parentElement;
        if (parent && hasMetadataSignal(parent)) signal = true;
      }
      if (!signal) continue;
      if (seen.has(el)) continue;
      seen.add(el);
      raw.push(el);
    }
    // Group: drop an ancestor if a descendant owns metadata.
    return raw.filter(function (el) {
      return !raw.some(function (other) {
        if (other === el) return false;
        if (!el.contains(other)) return false;
        return hasMetadataSignal(other);
      });
    });
  }

  function doExtract() {
    const info = getMancheObserved();
    const observedDt = info.observedRaw ? parseUtc(info.observedRaw) : null;

    const survivors = [];
    const candidates = discoverCandidates();
    for (const blockEl of candidates) {
      if ((blockEl.tagName || "").toLowerCase() === "p") continue;
      const meta = parseMetadata(blockEl);
      const resolved = resolveMeta(blockEl, meta);
      const res = evaluate(resolved, observedDt || info.observedRaw);
      if (!res[0]) continue;
      const text = blockText(blockEl);
      const blocId = (function () {
        if (blockEl.id) return blockEl.id;
        for (const ident of (resolved.ids || [])) {
          if (/^info-/i.test(ident)) return "bloc-" + ident.slice(5);
        }
        return (resolved.ids && resolved.ids.length) ? resolved.ids[0] : null;
      })();
      survivors.push({
        bloc: blocId,
        version: resolved.version,
        source: resolved.source,
        statut: resolved.status,
        valide_de: fmtDt(resolved.valide_de),
        valide_jusqua: fmtDt(resolved.valide_jusqua),
        raison: res[1],
        _text: text
      });
    }

    const distinct = new Map();
    for (const rec of survivors) {
      if (!distinct.has(rec._text)) distinct.set(rec._text, []);
      distinct.get(rec._text).push(rec);
    }

    function publicRec(rec) {
      return {
        bloc: rec.bloc,
        version: rec.version,
        source: rec.source,
        statut: rec.statut,
        valide_de: rec.valide_de,
        valide_jusqua: rec.valide_jusqua,
        raison: rec.raison
      };
    }

    let etat, phrase, preuve, candidats;
    if (survivors.length === 0) {
      etat = "absente";
      phrase = null;
      preuve = null;
      candidats = [];
    } else if (distinct.size === 1) {
      etat = "trouvée";
      const text = distinct.keys().next().value;
      phrase = text;
      const first = distinct.get(text)[0];
      preuve = publicRec(first);
      candidats = survivors.map(publicRec);
    } else {
      etat = "ambiguë";
      phrase = null;
      preuve = null;
      candidats = survivors.map(publicRec);
    }

    for (const rec of survivors) delete rec._text;

    const result = {
      etat: etat,
      phrase: phrase,
      capture: info.capture,
      manche: info.manche,
      observation_utc: info.observedRaw,
      preuve: preuve,
      candidats: candidats,
      horodatage_execution: new Date().toISOString().replace(/\.\d{3}Z$/, "Z")
    };
    return result;
  }

  function run() {
    const captureBefore = getCapture();
    let result = doExtract();
    const captureAfter = getCapture();
    if (captureBefore !== captureAfter) {
      result = doExtract();
    }
    return result;
  }

  const result = run();
  console.log(JSON.stringify(result, null, 2));
  try { copy(JSON.stringify(result, null, 2)); } catch (e) {}
  window.p6Extract = function () {
    const r = run();
    console.log(JSON.stringify(r, null, 2));
    try { copy(JSON.stringify(r, null, 2)); } catch (e) {}
    return r;
  };
  return result;
})();
