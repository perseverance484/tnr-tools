// ==UserScript==
// @name         TNR sleep + stealth buttons
// @namespace    tnr-tools-quick
// @version      1.2.0
// @description  Adds small buttons to the TNR page: Sleep (go to sleep now) and Escape (when armed, the moment a fight you survive ends it puts you to sleep if you're in your village, otherwise starts travel to a sector you chose, and can sleep you on arrival). Every request is one the game's own Sleep and Travel buttons make, with your signed-in session.
// @match        *://www.theninja-rpg.com/*
// @match        *://theninja-rpg.com/*
// @grant        none
// @run-at       document-start
// @updateURL    https://raw.githubusercontent.com/perseverance484/tnr-tools/claude/project-thread-12aqyt/tools/tnr_sleep_stealth.user.js
// @downloadURL  https://raw.githubusercontent.com/perseverance484/tnr-tools/claude/project-thread-12aqyt/tools/tnr_sleep_stealth.user.js
// ==/UserScript==
//
// Requests (tRPC 11 batch wire format with superjson, same as the game client):
//   Sleep  -> POST /api/trpc/home.toggleSleep?batch=1        {"0":{"json":{"expectedStatus":"AWAKE"}}}
//             expectedStatus AWAKE means it can only ever put you to sleep, never wake you.
//   Travel -> POST /api/trpc/travel.startGlobalMove?batch=1  {"0":{"json":{"sector":N}}}
//   Arrive -> POST /api/trpc/travel.finishGlobalMove?batch=1 (no input)
//
// Escape: the script reads the game's own combat.performAction / combat.getBattle answers
// (it never sends combat requests). When one carries a fight result with you still standing,
// it runs: Sleep; if the game refuses sleep here (not your village sector, war-torn
// battleground), Travel to the escape sector; optionally Arrive + Sleep when the trip ends.
// The server decides everything; this script only follows its answers.
(() => {
  "use strict";
  if (window.top !== window.self) return;
  const STORE = "tnrQuickEscape";
  const RELOAD_MS = 1500;
  const realFetch = window.fetch.bind(window);

  const NO_INPUT = { json: null, meta: { values: ["undefined"], v: 1 } };
  const sleepCall = () => ({ path: "home.toggleSleep", input: { json: { expectedStatus: "AWAKE" } } });
  const travelCall = (sector) => ({ path: "travel.startGlobalMove", input: { json: { sector } } });
  const arriveCall = () => ({ path: "travel.finishGlobalMove", input: NO_INPUT });

  const loadCfg = () => {
    try { return Object.assign({ armed: false, sector: null, sleepOnArrival: true }, JSON.parse(localStorage.getItem(STORE) || "{}")); }
    catch (_) { return { armed: false, sector: null, sleepOnArrival: true }; }
  };
  const saveCfg = (c) => { try { localStorage.setItem(STORE, JSON.stringify(c)); } catch (_) { /* storage full */ } };
  let cfg = loadCfg();

  const sleepMs = (ms) => new Promise((r) => setTimeout(r, ms));

  // Same identity the game uses: its Clerk session token when available, the cookie otherwise.
  async function authHeaders() {
    try {
      const s = window.Clerk && window.Clerk.session;
      if (s && typeof s.getToken === "function") {
        const t = await s.getToken();
        if (t) return { Authorization: "Bearer " + t };
      }
    } catch (_) { /* fall back to cookie */ }
    return {};
  }

  async function send({ path, input }) {
    let res;
    try {
      res = await realFetch(`/api/trpc/${path}?batch=1`, {
        method: "POST",
        credentials: "same-origin",
        headers: Object.assign({ "content-type": "application/json" }, await authHeaders()),
        body: JSON.stringify({ 0: input }),
      });
    } catch (e) {
      return { ok: false, message: "No connection: " + e.message };
    }
    let body = null;
    try { body = await res.json(); } catch (_) { /* not JSON */ }
    const el = Array.isArray(body) ? body[0] : body;
    if (el && el.result && el.result.data) {
      const data = el.result.data.json || {};
      return { ok: !!data.success, message: data.message || (data.success ? "Done" : "The game said no"), data };
    }
    if (el && el.error) {
      const code = el.error.json && el.error.json.data && el.error.json.data.code;
      if (code === "UNAUTHORIZED") return { ok: false, message: "Sign in to the game first." };
      if (code === "TOO_MANY_REQUESTS") return { ok: false, retry: true, message: "Too many requests." };
      return { ok: false, message: (el.error.json && el.error.json.message) || "The game returned an error" };
    }
    return { ok: false, message: `Unexpected answer from the game (HTTP ${res.status})` };
  }

  // The fight's settlement is written before the game answers, but give a lagging status a
  // few short retries rather than giving up on the first "in battle".
  const isLag = (m) => /in battle|status changed|try again|too many/i.test(m || "");
  async function sendRetry(call, tries = 6) {
    let out;
    for (let i = 0; i < tries; i++) {
      out = await send(call);
      if (out.ok || !(out.retry || isLag(out.message))) return out;
      await sleepMs(400);
    }
    return out;
  }

  // ---------- UI ----------
  // Mounted the way the Forge launcher is (proven on this page): a custom element, its look in a
  // shadow root, appended to <body> only after React has taken ownership of <body>, so hydration
  // can never claim it; a watchdog puts it back if the page ever drops it.
  const TAG = "tnr-quick-status";
  let host = null;
  let root = null; // shadow root holding the panel
  function toast(text, ok) {
    if (!root) return;
    const panel = root.querySelector(".panel");
    let t = root.querySelector(".toast");
    if (!t) { t = document.createElement("div"); t.className = "toast"; panel.prepend(t); }
    t.textContent = text;
    t.style.borderColor = ok ? "#4caf50" : "#e57373";
    clearTimeout(t._timer);
    t._timer = setTimeout(() => t.remove(), ok ? 5000 : 8000);
  }
  let busy = false;
  const setBusy = (b) => { busy = b; if (root) root.querySelectorAll("button").forEach((x) => (x.disabled = b)); };

  function askSettings() {
    const raw = prompt("Escape sector: where to travel when a fight ends outside your village (sector number)", cfg.sector == null ? "" : String(cfg.sector));
    if (raw === null) return false;
    const n = Number(String(raw).trim());
    if (!Number.isInteger(n) || n < 0) { toast("That isn't a sector number.", false); return false; }
    cfg.sector = n;
    cfg.sleepOnArrival = confirm(`Sleep as soon as you land in sector ${n}? (Only works if it's your village sector.)\nOK = yes, Cancel = no`);
    saveCfg(cfg);
    return true;
  }

  function paintEscape() {
    const b = root && root.querySelector(".escape");
    if (!b) return;
    b.textContent = cfg.armed ? `Escape: ON → ${cfg.sector}` : "Escape: off";
    b.style.background = cfg.armed ? "rgba(46,125,50,.95)" : "rgba(20,24,34,.9)";
  }

  const explainSleep = (m) => {
    if (/status changed/i.test(m)) return "You're not awake right now (already asleep, in battle, traveling or in hospital).";
    if (/wrong sector/i.test(m)) return "You can only sleep in your village's sector.";
    return m;
  };

  function button(label, cls, onClick) {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = label; if (cls) b.className = cls;
    for (const ev of ["pointerdown", "mousedown", "touchstart"]) b.addEventListener(ev, (e) => e.stopPropagation());
    b.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); onClick(b); });
    return b;
  }

  function mount() {
    if (!document.body || document.querySelector(TAG)) return false;
    host = document.createElement(TAG);
    host.setAttribute("style", "all:initial;position:fixed;right:12px;bottom:62px;z-index:2147482000;");
    root = typeof host.attachShadow === "function" ? host.attachShadow({ mode: "open" }) : host;
    const style = document.createElement("style");
    style.textContent =
      ".panel{display:flex;flex-direction:column;align-items:flex-end;gap:6px;font:600 14px/1.2 system-ui,-apple-system,Roboto,sans-serif;}" +
      "button{all:initial;box-sizing:border-box;cursor:pointer;min-width:78px;padding:11px 14px;border-radius:10px;text-align:center;" +
      "font:600 14px system-ui,sans-serif;color:#fff;background:rgba(20,24,34,.9);box-shadow:0 4px 16px #0008;-webkit-tap-highlight-color:transparent;}" +
      "button[disabled]{opacity:.55;}" +
      ".row{display:flex;gap:6px;}" +
      ".gear{min-width:0;padding:11px 12px;}" +
      ".toast{max-width:250px;padding:8px 10px;border-radius:8px;color:#fff;background:rgba(20,24,34,.95);border:2px solid #888;font:500 13px/1.3 system-ui,sans-serif;}";
    const panel = document.createElement("div");
    panel.className = "panel";
    const row = document.createElement("div");
    row.className = "row";
    row.append(
      button("⚙", "gear", () => { if (askSettings()) { paintEscape(); toast(`Escape sector set to ${cfg.sector}.`, true); } }),
      button("Escape: off", "escape", () => {
        if (!cfg.armed && cfg.sector == null && !askSettings()) return;
        cfg.armed = !cfg.armed; saveCfg(cfg); paintEscape();
        toast(cfg.armed ? `Armed. When a fight you survive ends: sleep here if you can, else travel to ${cfg.sector}${cfg.sleepOnArrival ? " and sleep there" : ""}.` : "Escape is off.", true);
      }),
    );
    panel.append(row, button("Sleep", "", async (b) => {
      if (busy) return;
      setBusy(true); b.textContent = "…";
      const out = await send(sleepCall());
      toast(out.ok ? out.message : explainSleep(out.message), out.ok);
      if (out.ok) { setTimeout(() => location.reload(), RELOAD_MS); return; }
      setBusy(false); b.textContent = "Sleep";
    }));
    root.append(style, panel);
    document.body.appendChild(host);
    paintEscape();
    if (busy) setBusy(true);
    return true;
  }

  // React stamps <body> with __reactFiber$/__reactProps$ once it owns it; after that a node
  // appended to <body> is outside anything React reconciles. Fallback: page fully loaded and
  // the game's sign-in runtime started, or 4 s after load, whichever comes first.
  const hydrated = () => { try { return Object.keys(document.body || {}).some((k) => k.startsWith("__reactFiber$") || k.startsWith("__reactProps$")); } catch (_) { return false; } };
  let loadedAt = document.readyState === "complete" ? Date.now() : 0;
  window.addEventListener("load", () => { loadedAt = Date.now(); });
  const ready = () => !!document.body && (hydrated() ||
    (document.readyState === "complete" && ((window.Clerk && window.Clerk.loaded === true) || (loadedAt && Date.now() - loadedAt > 4000))));
  let announced = false;
  setInterval(() => {
    try {
      if (!ready()) return;
      if (mount() && !announced) { announced = true; console.info("[tnr-quick-status] buttons mounted"); }
    } catch (e) { console.error("[tnr-quick-status]", e); }
  }, 500);

  // ---------- Escape ----------
  const handled = new Set();
  let lastTrigger = 0;

  async function escape() {
    if (busy) return;
    setBusy(true);
    toast("Fight over. Escaping…", true);
    try {
      const slept = await sendRetry(sleepCall());
      if (slept.ok) { toast("Fight over: " + slept.message, true); setTimeout(() => location.reload(), RELOAD_MS); return; }
      if (cfg.sector == null) { toast("Couldn't sleep here (" + explainSleep(slept.message) + ") and no escape sector is set.", false); return; }
      const moved = await sendRetry(travelCall(cfg.sector));
      if (!moved.ok) { toast(`Couldn't sleep (${explainSleep(slept.message)}) or travel to ${cfg.sector} (${moved.message}).`, false); return; }
      const secs = Math.round(((moved.data && moved.data.durationMs) || 0) / 1000);
      toast(`Traveling to ${cfg.sector} (${secs}s). You can't be attacked while traveling.`, true);
      if (!cfg.sleepOnArrival) { setTimeout(() => location.reload(), RELOAD_MS); return; }
      const finishAt = moved.data && moved.data.data && moved.data.data.travelFinishAt;
      const waitMs = finishAt ? new Date(finishAt).getTime() - Date.now() : (moved.data && moved.data.durationMs) || 0;
      await sleepMs(Math.max(0, waitMs) + 300);
      let arrived;
      for (let i = 0; i < 8; i++) {
        arrived = await send(arriveCall());
        if (arrived.ok || !/not arrived/i.test(arrived.message)) break;
        await sleepMs(500);
      }
      const slept2 = await sendRetry(sleepCall());
      toast(slept2.ok ? `Landed in ${cfg.sector}: ${slept2.message}` : `Landed in ${cfg.sector} but couldn't sleep: ${explainSleep(slept2.message)}`, slept2.ok);
      setTimeout(() => location.reload(), RELOAD_MS);
    } finally {
      setTimeout(() => setBusy(false), RELOAD_MS + 200);
    }
  }

  function inspect(json) {
    if (!cfg.armed || !json || typeof json !== "object") return;
    const result = json.result;
    if (!result || typeof result !== "object" || typeof result.outcome !== "string") return;
    if (!(Number(result.curHealth) > 0)) return; // lost: the hospital already keeps you safe
    const battle = json.battle || json.battleUpdate;
    const id = (battle && battle.id) || "";
    if (id && handled.has(id)) return;
    if (!id && Date.now() - lastTrigger < 30000) return;
    if (id) handled.add(id);
    lastTrigger = Date.now();
    escape();
  }

  // Read (never alter) the game's own combat answers.
  window.fetch = function (input, init) {
    const p = realFetch(input, init);
    let url = "";
    try { url = typeof input === "string" ? input : (input && input.url) || String(input); } catch (_) { /* ignore */ }
    if (cfg.armed && url.includes("/api/trpc/") && /combat\.(performAction|getBattle)/.test(url)) {
      p.then((res) => res.clone().json()).then((body) => {
        (Array.isArray(body) ? body : [body]).forEach((el) => {
          try { inspect(el && el.result && el.result.data && el.result.data.json); } catch (_) { /* ignore */ }
        });
      }).catch(() => {});
    }
    return p;
  };
})();
