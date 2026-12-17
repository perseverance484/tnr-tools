import { test } from "node:test";
import assert from "node:assert/strict";
import { campTimes } from "../src/camps.js";
import { bestMinute, guardRecord, reportMessage, settle, freshStats, statsTick, sideScores } from "../src/camp_stats.js";
import realRoster from "../src/camp_roster.json" with { type: "json" };

const MIN = 60000;
const US = "HYO";
const cfg = { warId: "w1", ourSide: "attacker", ourVillageId: US, ourName: "Hyorin", theirName: "Akikaze", campDamage: 300 };
const roster = { firstAt: 1797511446, intervalMinutes: 300, durationMinutes: 60, count: 34, uncontested: [5], stats: cfg };
const t = campTimes(roster);

const memStorage = () => {
  const m = new Map();
  return { get: async (k) => m.get(k), put: async (k, v) => void m.set(k, structuredClone(v)) };
};

test("our score follows our side of the war", () => {
  assert.deepEqual(sideScores(cfg, { attackerScore: 70, defenderScore: 20 }), [70, 20]);
  assert.deepEqual(sideScores({ ourSide: "defender" }, { attackerScore: 70, defenderScore: 20 }), [20, 70]);
});

test("busiest minute counts our wins between reads about a minute apart", () => {
  const s = [[0, 0, 0], [60e3, 30, 0], [120e3, 70, 10], [300e3, 200, 10]];
  assert.equal(bestMinute(s), 4); // the 3-minute gap is ignored
});

test("guard record counts only kills in the camp sector while it was open", () => {
  const camp = { sector: 512, startsAt: t[0], endsAt: t[0] + 60 * MIN };
  const at = (m) => new Date(t[0] + m * MIN).toISOString();
  const kills = [
    { sector: 512, killedAt: at(5), killerVillageId: US, victimVillageId: "AKI", killer: { username: "Ann" } },
    { sector: 512, killedAt: at(6), killerVillageId: US, victimVillageId: "AKI", killer: { username: "Ann" } },
    { sector: 512, killedAt: at(7), killerVillageId: "AKI", victimVillageId: US, killer: { username: "Foe" } },
    { sector: 300, killedAt: at(8), killerVillageId: US, victimVillageId: "AKI", killer: { username: "Bo" } },
    { sector: 512, killedAt: at(70), killerVillageId: US, victimVillageId: "AKI", killer: { username: "Bo" } },
  ];
  assert.deepEqual(guardRecord(cfg, camp, kills), { kills: 2, losses: 1, top: { Ann: 2 } });
});

test("a won camp says who takes the damage and keeps running records", () => {
  const stats = freshStats();
  const camp = { n: 3, sector: 512, startsAt: t[2], endsAt: t[2] + 60 * MIN, samples: [[t[2] + 59 * MIN, 140, 60]] };
  const s = settle(cfg, stats, camp, { kills: 5, losses: 2, top: { Ann: 3, Bo: 2 } }, { our: 9450, ourMax: 10000, their: 8100, theirMax: 10000 });
  assert.equal(s.result, "win");
  assert.equal(s.wins, 14);
  assert.deepEqual(stats.totals.won, 1);
  assert.equal(stats.totals.dealt, 300);
  const m = reportMessage(cfg, roster, stats, s, t[3]);
  const e = m.embeds[0];
  assert.match(e.title, /Camp 3 report: Hyorin takes it/);
  assert.match(e.description, /Hyorin 140 · Akikaze 60/);
  assert.match(e.description, /Akikaze's town hall takes 300/);
  assert.match(JSON.stringify(e.fields), /Top guard: Ann \(3\)/);
  assert.deepEqual(m.allowed_mentions, { parse: [], users: [] });
});

test("a tie deals no damage", () => {
  const stats = freshStats();
  const camp = { n: 4, sector: 1, startsAt: t[3], endsAt: t[3] + 60 * MIN, samples: [[t[3] + 59 * MIN, 50, 50]] };
  const s = settle(cfg, stats, camp, { kills: 0, losses: 0, top: {} }, null);
  assert.equal(s.result, "tie");
  assert.equal(stats.totals.dealt + stats.totals.taken, 0);
  assert.match(reportMessage(cfg, roster, stats, s, null).embeds[0].description, /Nobody's town hall/);
});

test("statsTick samples an open camp, then reports it once it resolves", async () => {
  const storage = memStorage();
  const posts = [];
  const env = { CAMP_WEBHOOK: "https://discord.com/api/webhooks/1/x" };
  const fetchImpl = async (url, init) => (posts.push(JSON.parse(init.body)), new Response("{}", { status: 200 }));
  const row = (a, d) => ({ id: "c1", sector: 512, startsAt: new Date(t[0]).toISOString(), endsAt: new Date(t[0] + 60 * MIN).toISOString(), attackerScore: a, defenderScore: d });
  let open = true;
  let score = [0, 0];
  const calls = [];
  const game = {
    call: async (name) => {
      calls.push(name);
      if (name === "war.getWarKills") return [];
      return {
        camps: open ? [row(...score)] : [],
        "war.attackerWarHealth": 9000,
        "war.attackerWarHealthMax": 10000,
        "war.defenderWarHealth": 8000,
        "war.defenderWarHealthMax": 10000,
        "war.rules.campDamage": 300,
      };
    },
  };
  const live = [{ id: "c1", sector: 512, endsAt: row().endsAt }];
  await statsTick({ env, storage, game, roster, liveCamps: live, now: t[0] + 10 * MIN, fetchImpl });
  score = [40, 10];
  await statsTick({ env, storage, game, roster, liveCamps: live, now: t[0] + 11 * MIN, fetchImpl });
  // Closing inside this minute: it waits until just before the close to read.
  score = [90, 10];
  const waits = [];
  await statsTick({ env, storage, game, roster, liveCamps: live, now: t[0] + 59.5 * MIN, fetchImpl, sleep: async (ms) => waits.push(ms) });
  assert.equal(waits.length, 1);
  assert.ok(waits[0] > 0 && waits[0] < MIN);
  assert.equal(posts.length, 0);
  open = false;
  await statsTick({ env, storage, game, roster, liveCamps: [], now: t[0] + 61 * MIN, fetchImpl });
  assert.equal(posts.length, 1);
  assert.match(posts[0].embeds[0].title, /Camp 1 report: Hyorin takes it/);
  assert.match(posts[0].embeds[0].description, /Hyorin 90 · Akikaze 10/);
  assert.match(JSON.stringify(posts[0].embeds[0].fields), /Hyorin 9,000 \/ 10,000/);
  // Nothing more once it is reported, and no reads with no camps.
  const before = calls.length;
  await statsTick({ env, storage, game, roster, liveCamps: [], now: t[0] + 62 * MIN, fetchImpl });
  assert.equal(posts.length, 1);
  assert.equal(calls.length, before);
});

test("the real roster names the Akikaze war and our side", () => {
  assert.equal(realRoster.stats.warId, "6H4uGmwnlKbfEHmeQp1Ox");
  assert.equal(realRoster.stats.ourSide, "attacker");
  assert.equal(realRoster.stats.ourVillageId, "9FZf8b9E7tZJZTaChmhHB");
});
