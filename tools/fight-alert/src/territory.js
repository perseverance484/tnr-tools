// Territory War posts: tells the war channel when and where each Territory War is and how our
// village did. Posts with the same Discord webhook the camp pings used (secret CAMP_WEBHOOK).
//
// Off unless TERRITORY_ENABLED = "true". Read only in the game: territoryWar.getCurrent and
// nothing else. It never joins or makes a team, moves, or starts a fight.
//
// Per Territory War the channel keeps one message:
//   1. heads-up 10 minutes before (deleted once the opening post is up)
//   2. opening post with the sector; its standings are edited in place, and at the end it is
//      edited into the final result
// It never pings anyone: every message goes out with allowed_mentions empty.

import { webhookUrl } from "./camps.js";

const MIN = 60 * 1000;
const PAGE = "https://www.theninja-rpg.com/territory-war";

export const SETTINGS = {
  us: { id: "village:9FZf8b9E7tZJZTaChmhHB", name: "Hyorin" },
  headsUpMinutes: 10,
  latestOpeningMinutes: 15, // don't announce an opening with less than this left
  readEveryMinutes: 3, // while one is running...
  lastMinutes: 10, // ...and every minute this close to the end, or when someone nears 400
  // drizzle/constants.ts TERRITORY_WAR_*
  target: 400,
  guardianPoints: 5,
  pvpPoints: 3,
  teamSize: 3,
  tokens: 300000,
  boostPercent: 15,
  boostHours: 1,
};

const unix = (ms) => Math.floor(ms / 1000);
const ms = (d) => (d ? new Date(d).getTime() : null);
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
/** Clan names are typed by players: keep them from formatting the message or pinging anyone. */
const plain = (s) => String(s ?? "").replace(/[@<>*_`~|[\]()\\#\r\n]/g, "").slice(0, 60).trim() || "Unknown";

/** The parts of territoryWar.getCurrent the posts use; null when the answer has no usable event. */
export function readWar(res) {
  const e = res?.event;
  if (!e?.id || !ms(e.startsAt) || !ms(e.endsAt)) return null;
  const scores = (Array.isArray(res.scores) ? res.scores : [])
    .filter((x) => x.warId === undefined || x.warId === e.id)
    .map((x) => ({ id: x.competitorId, name: plain(x.name), points: Number(x.points) || 0, won: !!x.rewarded }))
    .filter((x) => x.points > 0)
    .sort((a, b) => b.points - a.points || a.name.localeCompare(b.name));
  return {
    id: e.id,
    sector: Number(e.sector),
    startsAt: ms(e.startsAt),
    endsAt: ms(e.endsAt),
    // Only a settled result counts as over: a fight can still finish scoring at the deadline.
    resolvedAt: ms(e.resolvedAt),
    nextAt: e.resolvedAt ? ms(res.nextStartsAt) : null,
    scores,
  };
}

/** "Tsukimori 20 · **Hyorin 10** · Akasumi 5", top five, ours always shown and in bold. */
export function standings(scores, s = SETTINGS) {
  const top = scores.slice(0, 5);
  const us = scores.find((x) => x.id === s.us.id);
  if (us && !top.includes(us)) top[4] = us;
  return top.map((x) => (x.id === s.us.id ? `**${x.name} ${x.points}**` : `${x.name} ${x.points}`)).join(" · ");
}

const link = `[Open Territory War](<${PAGE}>)`;

export function headsUpText(nextMs) {
  return `⏰ **Territory War opens <t:${unix(nextMs)}:R>**, at <t:${unix(nextMs)}:t>. The sector gets posted here when it opens.`;
}

export function openingText(war, s = SETTINGS) {
  return [
    `⚔️ **Territory War is open in Sector ${war.sector}!** It closes <t:${unix(war.endsAt)}:R>.`,
    `- Beat the guardian, solo or in a team of up to ${s.teamSize}: ${s.guardianPoints} points for each teammate who wins.`,
    `- Win a fight against a rival player there: ${s.pvpPoints} points.`,
    `- First to ${s.target} wins early. Otherwise the top score takes ${s.tokens.toLocaleString("en-US")} tokens and +${s.boostPercent}% training and profession XP for ${plural(s.boostHours, "hour")}.`,
    `**Score:** ${war.scores.length ? standings(war.scores, s) : "nobody has scored yet"}`,
    link,
  ].join("\n");
}

export function resultText(war, s = SETTINGS) {
  const winners = war.scores.filter((x) => x.won);
  const us = war.scores.find((x) => x.id === s.us.id);
  const next = war.nextAt ? `Next one opens <t:${unix(war.nextAt)}:R>, at <t:${unix(war.nextAt)}:t>.` : "";
  const out = [];
  if (!winners.length) {
    out.push(`🏁 **The Territory War in Sector ${war.sector} is over.** Nobody won it.`);
    if (war.scores.length) out.push(`**Final score:** ${standings(war.scores, s)}`);
  } else if (us?.won) {
    const others = winners.filter((x) => x !== us).map((x) => x.name);
    out.push(
      others.length
        ? `🏆 **${s.us.name} tied for the win in Sector ${war.sector}, with ${others.join(" and ")}!**`
        : `🏆 **${s.us.name} won the Territory War in Sector ${war.sector}!**`,
      `**Final score:** ${standings(war.scores, s)}`,
      `That's ${s.tokens.toLocaleString("en-US")} tokens for the village, and +${s.boostPercent}% training and profession XP until <t:${unix(war.resolvedAt + s.boostHours * 60 * MIN)}:t>.`,
    );
  } else {
    const names = winners.map((x) => x.name).join(" and ");
    out.push(`🏁 **${names} won the Territory War in Sector ${war.sector}.**`, `**Final score:** ${standings(war.scores, s)}`);
    out.push(us ? `${s.us.name} finished ${plural(winners[0].points - us.points, "point")} behind.` : `${s.us.name} didn't score in this one.`);
  }
  if (next) out.push(next);
  return out.join("\n");
}

export const freshTerritory = () => ({ war: null, lastReadAt: 0, headsUp: null, opening: null, trash: [], lastError: null, last: null });

/** Is a game read due this minute? None at all between wars until the next heads-up. */
export function readDue(state, now, s = SETTINGS) {
  const w = state.war;
  if (!w) return true;
  const since = now - state.lastReadAt;
  if (!w.resolvedAt) {
    if (now >= w.endsAt - s.lastMinutes * MIN || (w.scores[0]?.points || 0) >= s.target * 0.75) return true;
    return since >= s.readEveryMinutes * MIN - 10000;
  }
  if (!w.nextAt) return since >= 5 * MIN;
  if (now >= w.nextAt - 5000) return now < w.nextAt + 30 * MIN || since >= 5 * MIN; // waiting for it to open
  return headsUpDue(state, w, now, s) && w.nextAt - now > MIN;
}

function headsUpDue(state, w, now, s) {
  return !!w.nextAt && state.headsUp?.nextAt !== w.nextAt && now < w.nextAt && w.nextAt - now <= s.headsUpMinutes * MIN;
}

/** What to do with a fresh read. Pure: returns a list of { do, ... } steps in order. */
export function plan(state, war, now, s = SETTINGS) {
  const steps = [];
  const running = !war.resolvedAt && now < war.endsAt;
  const mine = state.opening?.warId === war.id;
  if (running && !mine && war.endsAt - now >= s.latestOpeningMinutes * MIN) {
    steps.push({ do: "open" });
  } else if (running && mine && state.opening.messageId && state.opening.score !== standings(war.scores, s)) {
    steps.push({ do: "edit" });
  } else if (war.resolvedAt && mine && !state.opening.done) {
    steps.push({ do: "result" });
  }
  if (war.resolvedAt && headsUpDue(state, war, now, s)) steps.push({ do: "headsUp" });
  return steps;
}

/** One Discord webhook call. method POST makes a message, PATCH edits one, DELETE removes one. */
export async function discord(env, method, messageId, body, fetchImpl = fetch) {
  const url = webhookUrl(env.CAMP_WEBHOOK);
  if (!url) return { ok: false, status: 0, error: env.CAMP_WEBHOOK ? "CAMP_WEBHOOK is not a Discord webhook URL" : "CAMP_WEBHOOK is not set" };
  if (messageId) {
    url.pathname = `${url.pathname.replace(/\/$/, "")}/messages/${messageId}`;
    url.search = "";
  }
  try {
    const res = await fetchImpl(url.toString(), {
      method,
      headers: { "content-type": "application/json" },
      ...(body ? { body: JSON.stringify(body) } : {}),
      signal: AbortSignal.timeout(10000),
    });
    const text = await res.text().catch(() => "");
    if (!res.ok) return { ok: false, status: res.status, error: text.replace(/\s+/g, " ").slice(0, 200) };
    let id = null;
    try {
      id = JSON.parse(text).id || null;
    } catch {}
    return { ok: true, status: res.status, id };
  } catch (err) {
    return { ok: false, status: 0, error: `could not reach Discord (${err.name})` };
  }
}

const mayPassLater = (r) => r.status === 0 || r.status === 429 || r.status >= 500;

/** One minute's work. game: a GameSession; storage: the Durable Object storage. */
export async function territoryTick({ env, storage, game, now = Date.now(), fetchImpl = fetch, settings = SETTINGS }) {
  const s = settings;
  const state = (await storage.get("territory")) || freshTerritory();
  const save = () => storage.put("territory", state);
  if (!state.trash.length && !readDue(state, now, s)) return state;

  // Messages whose removal Discord refused earlier.
  for (const id of state.trash.splice(0)) await remove(id);

  if (readDue(state, now, s)) {
    if (!(await game.signedIn())) {
      state.lastError = "not signed in to the game: no Territory War posts";
      await save();
      return state;
    }
    let war = null;
    try {
      const res = await within(20000, game.call("territoryWar.getCurrent", {}));
      war = readWar(res);
      if (!war) throw new Error("no Territory War in the answer");
      state.lastError = null;
    } catch (err) {
      state.lastError = `read: ${err.message}`;
      await save();
      return state;
    }
    state.war = war;
    state.lastReadAt = now;
    for (const step of plan(state, war, now, s)) await run(step.do, war);
    // A heads-up whose opening was never announced (missed or too late) doesn't stay up.
    if (state.headsUp?.messageId && now > state.headsUp.nextAt + 60 * MIN) {
      const id = state.headsUp.messageId;
      state.headsUp.messageId = null;
      await remove(id);
    }
  }
  await save();
  return state;

  async function run(kind, war) {
    const send = (content) =>
      discord(env, "POST", null, { username: env.CAMP_BOT_NAME || "Hyorin War Room", content, allowed_mentions: { parse: [] } }, fetchImpl);
    const edit = (content) => discord(env, "PATCH", state.opening.messageId, { content, allowed_mentions: { parse: [] } }, fetchImpl);
    let r;
    if (kind === "headsUp") {
      r = await send(headsUpText(war.nextAt));
      if (r.ok || !mayPassLater(r)) state.headsUp = { nextAt: war.nextAt, messageId: r.id || null };
    } else if (kind === "open") {
      r = await send(openingText(war, s));
      if (r.ok || !mayPassLater(r)) {
        state.opening = { warId: war.id, messageId: r.id || null, score: standings(war.scores, s), done: false };
        if (r.ok && state.headsUp?.messageId) {
          await remove(state.headsUp.messageId);
          state.headsUp.messageId = null;
        }
      }
    } else if (kind === "edit") {
      r = await edit(openingText(war, s));
      if (r.ok) state.opening.score = standings(war.scores, s);
      else if (r.status === 404) state.opening.messageId = null; // someone deleted it: leave it deleted
    } else if (kind === "result") {
      r = state.opening.messageId ? await edit(resultText(war, s)) : { ok: true, status: 0 };
      if (r.ok || !mayPassLater(r)) state.opening.done = true;
    }
    state.last = { kind, sector: war.sector, ok: r.ok, status: r.status, at: new Date(now).toISOString() };
    if (!r.ok) state.lastError = `${kind} post: ${r.status} ${r.error}`;
  }

  async function remove(id) {
    const r = await discord(env, "DELETE", id, null, fetchImpl);
    if (!r.ok && mayPassLater(r)) state.trash.push(id);
  }
}

function within(limit, promise) {
  let timer;
  const late = new Promise((_, no) => {
    timer = setTimeout(() => no(new Error("the game took too long to answer")), limit);
  });
  return Promise.race([promise, late]).finally(() => clearTimeout(timer));
}
