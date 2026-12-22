/*
 * P6 · La Phrase fantôme — live reader for the logged-in Studrz tab.
 *
 * Paste this whole file in DevTools on the P6 page (only after the normal
 * login and verification, with "Autres publications" open), then run:
 *
 *   copy(JSON.stringify(await p6Extract(), null, 2))
 *
 * Rules of engagement: reads ONLY #sec-bulletin in the rendered DOM. No
 * network call, no session copy, no data sent anywhere. Same rules as
 * src/extract.py: official, not archived/expired, published and valid at
 * observation time (start inclusive, end exclusive), NFC + space collapse.
 */
(() => {
  "use strict";

  const SCHEMA = "p6.phrase-fantome/1";
  const INFO_ID = /^info-/i;
  const BLOC_ID = /^bloc-/i;
  const SOURCES = { official: "official", officiel: "official", "bulletin officiel": "official",
    example: "example", exemple: "example", "démonstration": "example", demonstration: "example", demo: "example" };
  const STATUSES = { current: "current", "en vigueur": "current", valide: "current",
    archive: "archive", archivé: "archive", archived: "archive",
    expired: "expired", expiré: "expired", expire: "expired", "échu": "expired", echu: "expired" };

  const trimSpace = (s) => (s || "").replace(/\s+/gu, " ").trim();
  const key = (s) => { const v = trimSpace(s).toLowerCase(); return v || null; };

  function normText(s) {
    return (s || "").normalize("NFC").replace(/\s+/gu, " ").trim();
  }

  function parseUtc(raw) {
    if (!raw) return null;
    let v = String(raw).trim();
    if (/[zZ]$/.test(v)) v = v.slice(0, -1) + "+00:00";
    const d = new Date(v);
    return Number.isNaN(d.getTime()) ? null : d;
  }

  function fmtUtc(d) {
    if (!d) return null;
    const p = (n) => String(n).padStart(2, "0");
    return `${d.getUTCFullYear()}-${p(d.getUTCMonth() + 1)}-${p(d.getUTCDate())}T${p(d.getUTCHours())}:${p(d.getUTCMinutes())}:${p(d.getUTCSeconds())}Z`;
  }

  function parseLabel(label) {
    const out = {};
    if (!label) return out;
    for (const part of label.split(/[·•]/).map((p) => p.trim()).filter(Boolean)) {
      const low = part.toLowerCase();
      if (SOURCES[low]) out.source = SOURCES[low];
      else if (STATUSES[low]) out.status = STATUSES[low];
      const m = part.match(/^v(\d+)$/i);
      if (m) out.version = m[1];
      if (/^[A-Za-z]$/.test(part) && !out.letter) out.letter = part;
    }
    return out;
  }

  function attrIn(block, name) {
    if (block.getAttribute(name)) return block.getAttribute(name).trim();
    const el = block.querySelector(`[${name}]`);
    return el ? (el.getAttribute(name) || "").trim() || null : null;
  }

  function labelIn(block, root) {
    const b = block.querySelector('b[id^="info-"]');
    if (b && trimSpace(b.textContent)) return trimSpace(b.textContent);
    if (block.getAttribute("aria-label")) return block.getAttribute("aria-label").trim();
    const lb = block.getAttribute("aria-labelledby");
    if (lb) {
      const t = root.querySelector("#" + CSS.escape(lb.split(/\s+/)[0]));
      if (t && trimSpace(t.textContent)) return trimSpace(t.textContent);
    }
    const any = block.querySelector("[aria-label]");
    return any ? any.getAttribute("aria-label").trim() : null;
  }

  function contentText(block) {
    const clone = block.cloneNode(true);
    for (const sel of ["small", "time", "figcaption"]) {
      clone.querySelectorAll(sel).forEach((n) => n.remove());
    }
    clone.querySelectorAll('[id^="info-"]').forEach((n) => n.remove());
    return normText(clone.textContent || "");
  }

  function findBlocks(root) {
    const blocks = Array.from(root.querySelectorAll('[id^="bloc-"]'));
    if (blocks.length) return blocks;
    const out = [];
    const all = Array.from(root.querySelectorAll("*"));
    for (const el of all) {
      const hasMeta = ["data-source", "data-status", "data-version", "data-from", "data-until", "aria-label"]
        .some((a) => el.getAttribute(a)) || el.querySelector('b[id^="info-"]');
      if (!hasMeta) continue;
      if (out.some((p) => p.contains(el))) continue;
      out.push(el);
    }
    return out;
  }

  function readBlock(block, root) {
    const label = labelIn(block, root);
    const lab = parseLabel(label);
    const times = Array.from(block.querySelectorAll("time[datetime]")).map((t) => t.getAttribute("datetime").trim());
    const fromRaw = attrIn(block, "data-from") || (times[0] || null);
    const untilRaw = attrIn(block, "data-until") || (times[1] || null);
    const publishedRaw = attrIn(block, "data-published") || attrIn(block, "data-publication");
    const dFrom = parseUtc(fromRaw);
    const dUntil = parseUtc(untilRaw);
    return {
      bloc: block.getAttribute("id") || (lab.letter ? `bloc-${lab.letter}` : null),
      source: SOURCES[key(attrIn(block, "data-source"))] || lab.source,
      status: STATUSES[key(attrIn(block, "data-status"))] || lab.status,
      version: attrIn(block, "data-version") || lab.version || null,
      from: dFrom,
      until: dUntil,
      published: parseUtc(publishedRaw) || dFrom,
      texte: contentText(block),
    };
  }

  function validate(c, observed) {
    if (c.source !== "official") return [false, `source non officielle (${c.source || "inconnue"})`];
    if (c.status === "archive") return [false, "archive"];
    if (c.status === "expired") return [false, "expiré"];
    if (!c.from || !c.until) return [false, "dates de validité manquantes"];
    const t = observed.getTime();
    if (t < c.from.getTime()) return [false, "pas encore valide (début > observation)"];
    if (!(t < c.until.getTime())) return [false, "hors de la fenêtre de validité (fin exclue)"];
    if (c.published && t < c.published.getTime()) return [false, "pas encore publié"];
    if (!c.texte) return [false, "texte vide"];
    return [true, "valide"];
  }

  function once() {
    const root = document.querySelector("#sec-bulletin");
    if (!root) return { error: "#sec-bulletin introuvable" };
    const captureBefore = root.getAttribute("data-capture") || null;
    const observedRaw = root.getAttribute("data-observed") || null;
    const observed = parseUtc(observedRaw);
    if (!captureBefore) return { error: "data-capture absent sur #sec-bulletin" };
    if (!observed) return { error: "data-observed absent ou illisible" };

    const retained = [];
    const rejected = [];
    const blocks = findBlocks(root);
    if (!blocks.length) return { error: "aucun bloc candidat dans #sec-bulletin" };

    for (const el of blocks) {
      const c = readBlock(el, root);
      const [ok, reason] = validate(c, observed);
      if (ok) retained.push(c);
      else rejected.push({ bloc: c.bloc, version: c.version, raison: reason });
    }

    const captureAfter = root.getAttribute("data-capture") || null;
    if (captureAfter !== captureBefore) return { changed: true, captureBefore, captureAfter };

    const distinct = new Map();
    for (const c of retained) {
      if (!distinct.has(c.texte)) distinct.set(c.texte, []);
      distinct.get(c.texte).push(c);
    }

    const scored = (c) => ({
      bloc: c.bloc, version: c.version, source: "official", status: c.status,
      from: fmtUtc(c.from), until: fmtUtc(c.until), published: fmtUtc(c.published), texte: c.texte,
    });

    let etat, texte = null, preuve = null, notes;
    if (distinct.size === 0) {
      etat = "absente"; notes = "aucun candidat valide";
    } else if (distinct.size === 1) {
      etat = "trouvée";
      const [[txt, group]] = Array.from(distinct.entries());
      texte = txt;
      const f = group[0];
      preuve = {
        bloc: f.bloc, version: f.version, source: "official", status: f.status,
        from: fmtUtc(f.from), until: fmtUtc(f.until), published: fmtUtc(f.published),
        raison: "officiel, non archivé, publié et valide à l'observation (début inclus, fin exclue)",
      };
      notes = "un seul texte distinct valide" + (group.length > 1 ? ` (${group.length} blocs concordants)` : "");
    } else {
      etat = "ambiguë"; notes = "plusieurs textes valides distincts sans critère pour trancher";
    }

    return {
      schema: SCHEMA,
      etat,
      texte,
      capture: captureBefore,
      manche: root.getAttribute("data-manche") || root.getAttribute("data-round") || null,
      observed: fmtUtc(observed),
      preuve,
      candidats_retenus: retained.map(scored),
      rejets: rejected,
      notes,
    };
  }

  window.p6Extract = async function p6Extract(maxTries = 3, waitMs = 1500) {
    for (let i = 0; i < maxTries; i++) {
      const result = once();
      if (result.changed) {
        await new Promise((r) => setTimeout(r, waitMs));
        continue;
      }
      return result;
    }
    return { error: "data-capture a changé pendant la lecture (renouvellement) ; relancez sur la nouvelle manche." };
  };

  console.log("p6Extract prêt. Lancez : copy(JSON.stringify(await p6Extract(), null, 2))");
})();
