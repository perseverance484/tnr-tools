// War camp pings: posts to the war channel's Discord webhook (Worker secret CAMP_WEBHOOK)
// when a war camp is about to open and when it goes live, pinging the camp's clearer and the
// guards who signed up for that camp in src/camp_roster.json.
//
// Off unless CAMPS_ENABLED = "true". Game reads (live camps) need the same game sign-in the
// lobby swap uses; without it only the schedule heads-ups go out. One game read a minute:
// war.getWarCampNotices (open camps for the account's side: id, sector, endsAt). It never
// moves, attacks or changes anything in the game.

/** Check the stored webhook is a Discord webhook URL; returns a URL (with wait=true) or null. */
export function webhookUrl(raw) {
  let u;
  try {
    u = new URL(String(raw || "").trim());
  } catch {
    return null;
  }
  const hostOk = ["discord.com", "discordapp.com", "canary.discord.com", "ptb.discord.com"].includes(u.hostname);
  if (u.protocol !== "https:" || !hostOk || !/^\/api\/(v\d+\/)?webhooks\/\d+\/[\w-]+\/?$/.test(u.pathname)) {
    return null;
  }
  u.search = "";
  u.searchParams.set("wait", "true");
  return u;
}

const MIN = 60 * 1000;
export const HEADS_UP_MIN = 10;
const MATCH_MS = 20 * MIN; // a live camp belongs to the scheduled slot it starts within 20 min of
const PREV_OK_MS = 15 * MIN; // heads-ups go out only while the schedule has held so far

/** Scheduled start of every camp, ms. */
export function campTimes(roster) {
  const first = Number(roster.firstAt) * 1000;
  const step = Number(roster.intervalMinutes) * MIN;
  return Array.from({ length: Number(roster.count) }, (_, i) => first + i * step);
}

/** Camp number (1-based) for a live camp, from its start time; null if it fits no slot. */
export function campNumber(roster, startsAtMs) {
  const times = campTimes(roster);
  let best = null;
  times.forEach((t, i) => {
    const d = Math.abs(t - startsAtMs);
    if (d <= MATCH_MS && (best === null || d < best.d)) best = { n: i + 1, d };
  });
  return best ? best.n : null;
}

const isId = (s) => /^\d{15,21}$/.test(String(s));

/**
 * One person as the message shows them: a ping when their Discord id is known, their name in
 * bold otherwise. Roster entries are names from roster.people or bare Discord ids.
 */
export function who(roster, entry) {
  const key = String(entry);
  if (isId(key)) return { id: key, text: `<@${key}>` };
  const id = roster.people?.[key]?.discordId;
  return isId(id) ? { id: String(id), text: `<@${id}>` } : { id: null, text: `**${key}**` };
}

/** The clearer for camp n, or null when they sat this camp out (roster.clearer.skip). */
export function clearerFor(roster, n) {
  const c = roster.clearer;
  if (!c?.person) return null;
  if (n && (c.skip || []).map(Number).includes(Number(n))) return null;
  return who(roster, c.person);
}

/** The guards for camp n, without the clearer and without duplicates. */
export function guardsFor(roster, n) {
  const clearer = clearerFor(roster, n);
  const out = [];
  for (const entry of roster.guards?.[String(n)] || []) {
    const g = who(roster, entry);
    if (clearer && g.text === clearer.text) continue;
    if (!out.some((x) => x.text === g.text)) out.push(g);
  }
  return out;
}

/** Discord user ids to ping for camp n: the clearer, then that camp's guards. */
export function pingIds(roster, n) {
  const c = clearerFor(roster, n);
  return [c, ...guardsFor(roster, n)].filter((x) => x?.id).map((x) => x.id);
}

const unix = (ms) => Math.floor(ms / 1000);

/** Camps we don't plan to contest (roster.uncontested): no heads-up, no pings, a plain live post. */
export function uncontested(roster, n) {
  return !!n && (roster.uncontested || []).map(Number).includes(Number(n));
}

/** The heads-up message for camp n. */
export function headsUpMessage(roster, n, startMs) {
  const c = clearerFor(roster, n);
  const guards = guardsFor(roster, n);
  const lines = [
    `⏰ **Camp ${n} opens <t:${unix(startMs)}:R>** (<t:${unix(startMs)}:t>). The sector shows when it opens.`,
    c ? `🦥 ${c.text} clears.` : "🦥 No clearer signed up for this one. Anyone who can clear it, please take it.",
    guards.length
      ? `🛡️ Guards: ${guards.map((g) => g.text).join(" ")}`
      : "🛡️ Nobody has signed up to guard this one yet. Anyone who can make it, please come.",
  ];
  return { content: lines.join("\n"), allowed_mentions: { parse: [], users: pingIds(roster, n) } };
}

/**
 * The live message for a camp. n may be null when the camp fits no scheduled slot. One ping per
 * camp: when the heads-up already pinged everyone (pinged = true), the live post still shows
 * their names but notifies nobody.
 */
export function liveMessage(roster, n, sector, endsMs, pinged = false) {
  if (uncontested(roster, n)) {
    return {
      content: `🏕️ **Camp ${n} is live in Sector ${sector}**, closes <t:${unix(endsMs)}:R>.\nWe aren't contesting this one. Anyone awake is welcome to try it.`,
      allowed_mentions: { parse: [], users: [] },
    };
  }
  const c = clearerFor(roster, n);
  const guards = n ? guardsFor(roster, n) : [];
  const title = n ? `Camp ${n} is live in Sector ${sector}` : `A war camp is live in Sector ${sector}`;
  const lines = [
    `🏕️ **${title}**, closes <t:${unix(endsMs)}:R>.`,
    c ? `🦥 ${c.text}, it's yours to clear.` : "🦥 No clearer signed up for this one. Anyone who can clear it, please take it.",
    guards.length
      ? `🛡️ Guards, get to Sector ${sector}: ${guards.map((g) => g.text).join(" ")}`
      : `🛡️ Anyone who can, get to Sector ${sector} and guard.`,
  ];
  const users = pinged ? [] : n ? pingIds(roster, n) : c?.id ? [c.id] : [];
  return { content: lines.join("\n"), allowed_mentions: { parse: [], users } };
}

/** What to send this minute. state = { headsUp: [n], live: {campId: n}, observed: {n: startMs} }. */
export function plan(roster, state, liveCamps, now) {
  const out = [];
  const times = campTimes(roster);
  for (const camp of liveCamps || []) {
    if (!camp?.id || state.live[camp.id] !== undefined) continue;
    const endsMs = new Date(camp.endsAt).getTime();
    if (!Number.isFinite(endsMs) || endsMs <= now) continue;
    const startMs = endsMs - Number(roster.durationMinutes || 60) * MIN;
    const n = campNumber(roster, startMs);
    out.push({ kind: "live", campId: camp.id, n, startMs, message: liveMessage(roster, n, camp.sector, endsMs, !!n && state.headsUp.includes(n)) });
  }
  times.forEach((t, i) => {
    const n = i + 1;
    if (state.headsUp.includes(n) || uncontested(roster, n)) return;
    if (now < t - HEADS_UP_MIN * MIN || now >= t) return;
    // Only while the schedule has held: camp 1, or the camp before was seen at its time.
    if (n > 1) {
      const prev = state.observed[String(n - 1)];
      if (!prev || Math.abs(prev - times[i - 1]) > PREV_OK_MS) return;
    }
    out.push({ kind: "headsUp", n, message: headsUpMessage(roster, n, t) });
  });
  return out;
}

/** Post one message to the camp webhook. Returns { ok, status, error }. */
export async function postCamp(env, message, fetchImpl = fetch) {
  const target = webhookUrl(env.CAMP_WEBHOOK);
  if (!target) return { ok: false, status: 0, error: env.CAMP_WEBHOOK ? "CAMP_WEBHOOK is not a Discord webhook URL" : "CAMP_WEBHOOK is not set" };
  for (const wait of [0, 2000]) {
    if (wait) await new Promise((r) => setTimeout(r, wait));
    let res;
    try {
      res = await fetchImpl(target.toString(), {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ username: env.CAMP_BOT_NAME || "Hyorin War Room", ...message }),
      });
    } catch (err) {
      if (wait) return { ok: false, status: 0, error: `could not reach Discord: ${err.message}` };
      continue;
    }
    if (res.ok) return { ok: true, status: res.status };
    const text = (await res.text().catch(() => "")).replace(/\s+/g, " ").slice(0, 300);
    if (res.status !== 429 && res.status < 500) return { ok: false, status: res.status, error: text };
    if (wait) return { ok: false, status: res.status, error: text };
  }
  return { ok: false, status: 0, error: "gave up" };
}

/** One minute's work. game: a GameSession; storage: the Durable Object storage. */
export async function campTick({ env, storage, game, roster, now = Date.now(), fetchImpl = fetch }) {
  const state = (await storage.get("camps")) || { headsUp: [], live: {}, observed: {}, last: null, lastError: null };
  let liveCamps = [];
  let readOk = false;
  if (await game.signedIn()) {
    try {
      const res = await game.call("war.getWarCampNotices", {});
      liveCamps = Array.isArray(res) ? res : [];
      readOk = true;
    } catch (err) {
      state.lastError = `camp read: ${err.message}`;
    }
  } else {
    state.lastError = "not signed in to the game: live camp pings are off, heads-ups only";
  }
  for (const item of plan(roster, state, liveCamps, now)) {
    const result = await postCamp(env, item.message, fetchImpl);
    if (item.kind === "live" && item.n) state.observed[String(item.n)] = item.startMs;
    // A refusal that may pass later (rate limit, Discord down, no webhook yet) is tried
    // again next minute while the camp or the heads-up window is still open.
    const retry = !result.ok && (result.status === 0 || result.status === 429 || result.status >= 500);
    if (!retry) {
      if (item.kind === "live") state.live[item.campId] = item.n;
      else state.headsUp.push(item.n);
    }
    state.last = { kind: item.kind, n: item.n, ok: result.ok, status: result.status, error: result.error || null, at: new Date(now).toISOString() };
    if (!result.ok) state.lastError = `camp post: ${result.status} ${result.error}`;
  }
  if (readOk && state.lastError?.startsWith("camp read")) state.lastError = null;
  // Keep the live map small: camps resolve within the hour.
  const ids = Object.keys(state.live);
  if (ids.length > 60) for (const id of ids.slice(0, ids.length - 60)) delete state.live[id];
  await storage.put("camps", state);
  // This minute's open camps go to the camp reports (not stored).
  return { ...state, liveCamps: readOk ? liveCamps : [] };
}
