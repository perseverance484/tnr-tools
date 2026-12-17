// ==UserScript==
// @name         TNR sleep + stealth buttons
// @namespace    tnr-tools-quick
// @version      1.1.0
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
  const ROOT_ID = "tnr-quick-status";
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
  let root = null;
  function toast(text, ok) {
    if (!root) return;
    let t = root.querySelector(".tqs-toast");
    if (!t) { t = document.createElement("div"); t.className = "tqs-toast"; root.prepend(t); }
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
    const b = root && root.querySelector(".tqs-escape");
    if (!b) return;
    b.textContent = cfg.armed ? `Escape: ON → ${cfg.sector}` : "Escape: off";
    b.style.background = cfg.armed ? "rgba(46,125,50,.92)" : "rgba(20,24,34,.88)";
  }

  function build() {
    const r = document.createElement("div");
    r.id = ROOT_ID;
    r.setAttribute("style", "all:initial;position:fixed;right:10px;bottom:62px;z-index:2147481000;" +
      "display:flex;flex-direction:column;align-items:flex-end;gap:6px;font:600 13px/1.2 system-ui,-apple-system,Roboto,sans-serif;");
    const style = document.createElement("style");
    style.textContent =
      `#${ROOT_ID} button{all:unset;box-sizing:border-box;min-width:76px;padding:9px 12px;border-radius:18px;` +
      `text-align:center;color:#fff;background:rgba(20,24,34,.88);border:1px solid rgba(255,255,255,.35);` +
      `box-shadow:0 2px 6px rgba(0,0,0,.4);cursor:pointer;-webkit-tap-highlight-color:transparent;}` +
      `#${ROOT_ID} button:active{transform:scale(.96);}` +
      `#${ROOT_ID} button[disabled]{opacity:.55;}` +
      `#${ROOT_ID} .tqs-row{display:flex;gap:6px;}` +
      `#${ROOT_ID} .tqs-gear{min-width:0;padding:9px 11px;}` +
      `#${ROOT_ID} .tqs-toast{max-width:250px;padding:8px 10px;border-radius:8px;color:#fff;` +
      `background:rgba(20,24,34,.95);border:2px solid #888;font-weight:500;}`;
    r.append(style);

    const row = document.createElement("div");
    row.className = "tqs-row";
    const gear = document.createElement("button");
    gear.type = "button"; gear.className = "tqs-gear"; gear.textContent = "⚙"; gear.title = "Escape settings";
    gear.addEventListener("click", () => { if (askSettings()) { paintEscape(); toast(`Escape sector set to ${cfg.sector}.`, true); } });
    const esc = document.createElement("button");
    esc.type = "button"; esc.className = "tqs-escape";
    esc.addEventListener("click", () => {
      if (!cfg.armed && cfg.sector == null && !askSettings()) return;
      cfg.armed = !cfg.armed; saveCfg(cfg); paintEscape();
      toast(cfg.armed ? `Armed. When a fight you survive ends: sleep here if you can, else travel to ${cfg.sector}${cfg.sleepOnArrival ? " and sleep there" : ""}.` : "Escape is off.", true);
    });
    row.append(gear, esc);

    const sleepBtn = document.createElement("button");
    sleepBtn.type = "button"; sleepBtn.textContent = "Sleep";
    sleepBtn.addEventListener("click", async () => {
      if (busy) return;
      setBusy(true); sleepBtn.textContent = "…";
      const out = await send(sleepCall());
      toast(out.ok ? out.message : explainSleep(out.message), out.ok);
      if (out.ok) { setTimeout(() => location.reload(), RELOAD_MS); return; }
      setBusy(false); sleepBtn.textContent = "Sleep";
    });

    r.append(row, sleepBtn);
    return r;
  }

  const explainSleep = (m) => {
    if (/status changed/i.test(m)) return "You're not awake right now (already asleep, in battle, traveling or in hospital).";
    if (/wrong sector/i.test(m)) return "You can only sleep in your village's sector.";
    return m;
  };

  const ensure = () => {
    if (!document.documentElement) return;
    if (!document.getElementById(ROOT_ID)) { root = build(); document.documentElement.appendChild(root); paintEscape(); }
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ensure); else ensure();
  setInterval(ensure, 2000);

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
