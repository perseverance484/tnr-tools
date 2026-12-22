// Camp reports: after each war camp closes, post a scoreboard to the camp webhook with the
// final camp score, guardian wins, the guards' kills and losses in the camp sector, both town
// halls, and running records for the war.
//
// Off unless CAMP_STATS_ENABLED = "true". Read only: war.getObjectiveWarInfo (open camps with
// their scores, town hall health) while a camp is open, and war.getWarKills once per closed
// camp. The game counts guardian wins per side, not per player, so the report shows side
// totals and never says which player beat the guardian.

import { campNumber, campTimes, postCamp, uncontested } from "./camps.js";

const MIN = 60 * 1000;
export const SCORE_PER_WIN = 10; // drizzle/constants.ts WAR_CAMP_SCORE_PER_WIN
const COLORS = { win: 0x5dade2, loss: 0xe74c3c, tie: 0x95a5a6 };
const fmt = (n) => Number(n || 0).toLocaleString("en-US");
const unix = (ms) => Math.floor(ms / 1000);

export const freshStats = () => ({
  camps: {},
  totals: { won: 0, lost: 0, tied: 0, dealt: 0, taken: 0, kills: 0, losses: 0, guards: {} },
  records: { mostWins: null, bestMinute: null },
  lastError: null,
});

/** Our side's and their side's score from a camp row. */
export function sideScores(cfg, row) {
  const att = Number(row.attackerScore || 0);
  const def = Number(row.defenderScore || 0);
  return cfg.ourSide === "attacker" ? [att, def] : [def, att];
}

/** Most of our guardian wins between two reads about a minute apart, over the camp. */
export function bestMinute(samples) {
  let best = 0;
  for (let i = 1; i < samples.length; i++) {
    const dt = samples[i][0] - samples[i - 1][0];
    if (dt < 45 * 1000 || dt > 75 * 1000) continue;
    best = Math.max(best, Math.round((samples[i][1] - samples[i - 1][1]) / SCORE_PER_WIN));
  }
  return best;
}

/** Guard kills and losses in the camp sector while it was open. */
export function guardRecord(cfg, camp, kills) {
  const from = camp.startsAt;
  const to = camp.endsAt;
  const out = { kills: 0, losses: 0, top: {} };
  for (const k of kills || []) {
    if (Number(k.sector) !== Number(camp.sector)) continue;
    const at = new Date(k.killedAt).getTime();
    if (!(at >= from && at <= to)) continue;
    if (k.killerVillageId === cfg.ourVillageId) {
      out.kills += 1;
      const name = k.killer?.username || "Unknown ninja";
      out.top[name] = (out.top[name] || 0) + 1;
    } else if (k.victimVillageId === cfg.ourVillageId) {
      out.losses += 1;
    }
  }
  return out;
}

/**
 * The camp hour's town hall swing for our side: the camp result plus everything the fights did
 * to both town halls while the camp was open. hp0 is both town halls at the camp's first read,
 * health is both after the camp resolved. Net is their loss minus ours, so the daily decay,
 * which hits both halls alike, cancels out. Fights is whatever of the net the camp didn't do.
 */
export function campSwing(cfg, camp, kills, health, result, dmg) {
  if (!camp.hp0 || !health) return null;
  const net = (Number(camp.hp0.their) - Number(health.their)) - (Number(camp.hp0.our) - Number(health.our));
  const campPart = result === "win" ? dmg : result === "loss" ? -dmg : 0;
  const out = { camp: campPart, fights: net - campPart, net, kills: 0, deaths: 0 };
  for (const k of kills || []) {
    const at = new Date(k.killedAt).getTime();
    if (!(at >= camp.startsAt && at <= camp.endsAt)) continue;
    if (k.killerVillageId === cfg.ourVillageId) out.kills += 1;
    else if (k.victimVillageId === cfg.ourVillageId) out.deaths += 1;
  }
  return out;
}

const signed = (n) => (n > 0 ? `+${fmt(n)}` : n < 0 ? `−${fmt(-n)}` : "0");

const topOf = (counts) =>
  Object.entries(counts || {}).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))[0] || null;

/** Fold one closed camp into the war totals and records; returns the camp's summary. */
export function settle(cfg, stats, camp, guards, health, kills = []) {
  const last = camp.samples[camp.samples.length - 1] || [camp.endsAt, 0, 0];
  const [our, their] = [last[1], last[2]];
  const result = our > their ? "win" : our < their ? "loss" : "tie";
  const dmg = Number(cfg.campDamage || 300);
  const t = stats.totals;
  if (result === "win") (t.won += 1), (t.dealt += dmg);
  else if (result === "loss") (t.lost += 1), (t.taken += dmg);
  else t.tied += 1;
  t.kills += guards.kills;
  t.losses += guards.losses;
  for (const [name, n] of Object.entries(guards.top)) t.guards[name] = (t.guards[name] || 0) + n;
  const wins = Math.round(our / SCORE_PER_WIN);
  const minute = bestMinute(camp.samples);
  const r = stats.records;
  if (wins > 0 && (!r.mostWins || wins > r.mostWins.wins)) r.mostWins = { wins, n: camp.n };
  if (minute > 0 && (!r.bestMinute || minute > r.bestMinute.wins)) r.bestMinute = { wins: minute, n: camp.n };
  return {
    n: camp.n,
    sector: camp.sector,
    our,
    their,
    result,
    damage: result === "tie" ? 0 : dmg,
    wins,
    theirWins: Math.round(their / SCORE_PER_WIN),
    minute,
    guards,
    health,
    swing: campSwing(cfg, camp, kills, health, result, result === "tie" ? 0 : dmg),
    lateRead: camp.endsAt - last[0] > 3 * MIN,
  };
}

/** The Discord message for one closed camp. */
export function reportMessage(cfg, roster, stats, s, nextStartMs) {
  const us = cfg.ourName || "Hyorin";
  const them = cfg.theirName || "Akikaze";
  const label = s.n ? `Camp ${s.n}` : "War camp";
  const title =
    s.result === "win" ? `🏕️ ${label} report: ${us} takes it` : s.result === "loss" ? `🏕️ ${label} report: ${them} takes it` : `🏕️ ${label} report: tied`;
  const outcome =
    s.result === "win"
      ? `${them}'s town hall takes ${fmt(s.damage)}.`
      : s.result === "loss"
        ? `Our town hall takes ${fmt(s.damage)}.`
        : "Nobody's town hall takes damage.";
  const desc = [`**${us} ${fmt(s.our)} · ${them} ${fmt(s.their)}** camp points`, outcome];
  if (s.swing) {
    const w = s.swing;
    desc.push(
      `Camp ${signed(w.camp)} · Fights ${signed(w.fights)} (${w.kills} kill${w.kills === 1 ? "" : "s"}, ${w.deaths} death${w.deaths === 1 ? "" : "s"}) · **Net ${signed(w.net)}**`,
    );
  }
  if (s.lateRead) desc.push("Final score read a few minutes before close, so it may be a little short.");
  if (nextStartMs) desc.push(`Next camp opens <t:${unix(nextStartMs)}:R>.`);
  const topCamp = topOf(s.guards.top);
  const t = stats.totals;
  const topWar = topOf(t.guards);
  const r = stats.records;
  const fields = [
    {
      name: "🦥 Guardian wins",
      value: `${us} ${s.wins} · ${them} ${s.theirWins}` + (s.minute ? `\nBusiest minute: ${s.minute} win${s.minute === 1 ? "" : "s"}` : ""),
      inline: true,
    },
    {
      name: `🛡️ Guards in Sector ${s.sector}`,
      value:
        `${s.guards.kills} kill${s.guards.kills === 1 ? "" : "s"} · ${s.guards.losses} loss${s.guards.losses === 1 ? "" : "es"}` +
        (topCamp ? `\nTop guard: ${topCamp[0]} (${topCamp[1]})` : ""),
      inline: true,
    },
  ];
  if (s.health)
    fields.push({
      name: "🏰 Town halls now",
      value: `${us} ${fmt(s.health.our)} / ${fmt(s.health.ourMax)}\n${them} ${fmt(s.health.their)} / ${fmt(s.health.theirMax)}`,
    });
  fields.push({
    name: "📊 Camps so far",
    value:
      `${t.won} won · ${t.lost} lost · ${t.tied} tied\n` +
      `Camp damage: ${fmt(t.dealt)} dealt · ${fmt(t.taken)} taken\n` +
      `Guard record: ${t.kills} kills · ${t.losses} losses`,
  });
  const rec = [];
  if (r.mostWins) rec.push(`Most guardian wins in a camp: ${r.mostWins.wins} (Camp ${r.mostWins.n})`);
  if (r.bestMinute) rec.push(`Busiest minute: ${r.bestMinute.wins} wins (Camp ${r.bestMinute.n})`);
  if (topWar) rec.push(`Top camp guard: ${topWar[0]}, ${topWar[1]} kill${topWar[1] === 1 ? "" : "s"}`);
  if (rec.length) fields.push({ name: "🏆 War records", value: rec.join("\n") });
  return {
    embeds: [{ title, description: desc.join("\n"), color: COLORS[s.result], fields }],
    allowed_mentions: { parse: [], users: [] },
  };
}

/** One minute's work, after campTick. liveCamps: this minute's war.getWarCampNotices rows. */
export async function statsTick({ env, storage, game, roster, liveCamps = [], now = Date.now(), fetchImpl = fetch, sleep }) {
  const cfg = roster.stats || {};
  if (!cfg.warId) return null;
  const stats = (await storage.get("campStats")) || freshStats();
  const open = Object.values(stats.camps).filter((c) => !c.reported);
  if (!liveCamps.length && !open.length) return stats;
  // Read the score as late as the camp allows: when one closes inside this minute, wait
  // until just before it closes.
  const ends = [...liveCamps.map((c) => new Date(c.endsAt).getTime()), ...open.map((c) => c.endsAt)];
  const closing = ends.filter((e) => e > now && e - now <= 62 * 1000).sort((a, b) => a - b)[0];
  let at = now;
  if (closing && sleep) {
    const wait = Math.max(0, closing - 4000 - now);
    await sleep(wait);
    at = now + wait;
  }
  let info;
  try {
    info = await game.call("war.getObjectiveWarInfo", { warId: cfg.warId }, [
      "camps",
      "war.attackerWarHealth",
      "war.defenderWarHealth",
      "war.attackerWarHealthMax",
      "war.defenderWarHealthMax",
      "war.rules.campDamage",
    ]);
  } catch (err) {
    stats.lastError = `stats read: ${err.message}`;
    await storage.put("campStats", stats);
    return stats;
  }
  const rows = Array.isArray(info?.camps) ? info.camps : [];
  const att = [info?.["war.attackerWarHealth"], info?.["war.attackerWarHealthMax"]];
  const def = [info?.["war.defenderWarHealth"], info?.["war.defenderWarHealthMax"]];
  const [o, th] = cfg.ourSide === "attacker" ? [att, def] : [def, att];
  const health = o[0] !== undefined && th[0] !== undefined ? { our: o[0], ourMax: o[1], their: th[0], theirMax: th[1] } : null;
  const campCfg = { ...cfg, campDamage: info?.["war.rules.campDamage"] ?? cfg.campDamage };
  for (const row of rows) {
    if (!row?.id) continue;
    const startsAt = new Date(row.startsAt).getTime();
    const endsAt = new Date(row.endsAt).getTime();
    const c = (stats.camps[row.id] ||= { n: campNumber(roster, startsAt), sector: row.sector, startsAt, endsAt, samples: [], reported: false });
    if (c.reported || at >= c.endsAt) continue;
    if (!c.hp0 && health) c.hp0 = { our: health.our, their: health.their };
    const [our, their] = sideScores(cfg, row);
    c.samples.push([at, our, their]);
    if (c.samples.length > 90) c.samples.splice(0, c.samples.length - 90);
  }
  // A tracked camp that no longer shows and has passed its end has been resolved.
  const showing = new Set(rows.map((r) => r.id));
  const done = Object.entries(stats.camps).filter(([id, c]) => !c.reported && !showing.has(id) && at >= c.endsAt);
  if (done.length) {
    let kills = [];
    try {
      kills = (await game.call("war.getWarKills", { warId: cfg.warId })) || [];
    } catch (err) {
      stats.lastError = `kills read: ${err.message}`;
      await storage.put("campStats", stats);
      return stats;
    }
    const times = campTimes(roster);
    for (const [, c] of done.sort((a, b) => a[1].endsAt - b[1].endsAt)) {
      const guards = guardRecord(cfg, c, kills);
      const s = settle(campCfg, stats, c, guards, health, kills);
      const next = c.n && c.n < times.length ? times[c.n] : null;
      const result = await postCamp(env, reportMessage(cfg, roster, stats, s, next && !uncontested(roster, c.n + 1) ? next : null), fetchImpl);
      c.reported = true;
      c.summary = { our: s.our, their: s.their, result: s.result, kills: guards.kills, losses: guards.losses, swing: s.swing, posted: result.ok };
      c.samples = [];
      if (!result.ok) stats.lastError = `report post: ${result.status} ${result.error}`;
    }
  }
  await storage.put("campStats", stats);
  return stats;
}
