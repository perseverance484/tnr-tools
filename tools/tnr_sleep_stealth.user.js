// ==UserScript==
// @name         TNR sleep + stealth buttons
// @namespace    tnr-tools-quick
// @version      1.0.0
// @description  Adds two small buttons to the TNR page: Sleep (go to sleep) and Stealth (turn stealth on). Each tap makes the same single request the game's own Sleep and Stealth buttons make, with your signed-in session, then reloads the page so the game shows the new state.
// @match        *://www.theninja-rpg.com/*
// @match        *://theninja-rpg.com/*
// @grant        none
// @run-at       document-idle
// @updateURL    https://raw.githubusercontent.com/perseverance484/tnr-tools/claude/project-thread-12aqyt/tools/tnr_sleep_stealth.user.js
// @downloadURL  https://raw.githubusercontent.com/perseverance484/tnr-tools/claude/project-thread-12aqyt/tools/tnr_sleep_stealth.user.js
// ==/UserScript==
//
// What each button sends (tRPC 11 batch wire format with superjson, same as the game client):
//   Sleep   -> POST /api/trpc/home.toggleSleep?batch=1        {"0":{"json":{"expectedStatus":"AWAKE"}}}
//              expectedStatus AWAKE means it can only ever put you to sleep, never wake you.
//   Stealth -> POST /api/trpc/stealth.activateStealth?batch=1 {"0":{"json":null,"meta":{"values":["undefined"],"v":1}}}
// The server's own guards decide everything (home village sector, battle, travel, cooldown);
// this script only shows the game's answer. Nothing else is read or written.
(() => {
  "use strict";
  if (window.top !== window.self) return;
  const ROOT_ID = "tnr-quick-status";
  const RELOAD_MS = 1400;

  const CALLS = {
    sleep: { path: "home.toggleSleep", input: { json: { expectedStatus: "AWAKE" } } },
    stealth: { path: "stealth.activateStealth", input: { json: null, meta: { values: ["undefined"], v: 1 } } },
  };

  // Plain-language versions of the game's answers that would otherwise read oddly here.
  const explain = (key, message) => {
    if (key === "sleep" && /status changed/i.test(message))
      return "You're not awake right now (already asleep, in battle, traveling or in hospital).";
    if (key === "sleep" && /wrong sector/i.test(message))
      return "You can only sleep in your village's sector.";
    return message;
  };

  async function send(key) {
    const { path, input } = CALLS[key];
    let res;
    try {
      res = await fetch(`/api/trpc/${path}?batch=1`, {
        method: "POST",
        credentials: "same-origin",
        headers: { "content-type": "application/json" },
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
      return { ok: !!data.success, message: explain(key, data.message || (data.success ? "Done" : "The game said no")) };
    }
    if (el && el.error) {
      const code = el.error.json && el.error.json.data && el.error.json.data.code;
      if (code === "UNAUTHORIZED") return { ok: false, message: "Sign in to the game first." };
      if (code === "TOO_MANY_REQUESTS") return { ok: false, message: "Too many requests. Wait a moment and tap again." };
      return { ok: false, message: (el.error.json && el.error.json.message) || "The game returned an error" };
    }
    return { ok: false, message: `Unexpected answer from the game (HTTP ${res.status})` };
  }

  function toast(root, text, ok) {
    let t = root.querySelector(".tqs-toast");
    if (!t) {
      t = document.createElement("div");
      t.className = "tqs-toast";
      root.prepend(t);
    }
    t.textContent = text;
    t.style.borderColor = ok ? "#4caf50" : "#e57373";
    clearTimeout(t._timer);
    t._timer = setTimeout(() => t.remove(), ok ? 4000 : 7000);
  }

  function build() {
    const root = document.createElement("div");
    root.id = ROOT_ID;
    root.setAttribute("style", "all:initial;position:fixed;right:10px;bottom:62px;z-index:2147481000;" +
      "display:flex;flex-direction:column;align-items:flex-end;gap:6px;font:600 13px/1.2 system-ui,-apple-system,Roboto,sans-serif;");
    const style = document.createElement("style");
    style.textContent =
      `#${ROOT_ID} button{all:unset;box-sizing:border-box;min-width:76px;padding:9px 12px;border-radius:18px;` +
      `text-align:center;color:#fff;background:rgba(20,24,34,.88);border:1px solid rgba(255,255,255,.35);` +
      `box-shadow:0 2px 6px rgba(0,0,0,.4);cursor:pointer;-webkit-tap-highlight-color:transparent;}` +
      `#${ROOT_ID} button:active{transform:scale(.96);}` +
      `#${ROOT_ID} button[disabled]{opacity:.55;}` +
      `#${ROOT_ID} .tqs-toast{max-width:240px;padding:8px 10px;border-radius:8px;color:#fff;` +
      `background:rgba(20,24,34,.95);border:2px solid #888;font-weight:500;}`;
    root.append(style);
    const make = (key, label) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = label;
      b.addEventListener("click", async () => {
        if (b.disabled) return;
        root.querySelectorAll("button").forEach((x) => (x.disabled = true));
        b.textContent = "…";
        const out = await send(key);
        toast(root, out.message, out.ok);
        if (out.ok) { setTimeout(() => location.reload(), RELOAD_MS); return; }
        root.querySelectorAll("button").forEach((x) => (x.disabled = false));
        b.textContent = label;
      });
      return b;
    };
    root.append(make("stealth", "Stealth"), make("sleep", "Sleep"));
    return root;
  }

  // The game re-renders <body> after hydration and can drop foreign nodes, so attach to <html>
  // and put the buttons back if anything removes them.
  const ensure = () => {
    if (!document.getElementById(ROOT_ID)) document.documentElement.appendChild(build());
  };
  ensure();
  setInterval(ensure, 2000);
})();
