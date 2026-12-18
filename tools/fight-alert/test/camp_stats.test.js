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

// Camp 3 of the Akikaze war (Dec 17, 22:44-23:44Z): the kills as war.getWarKills listed them,
// read live Dec 18 01:15Z. Town hall numbers here are made up to match the +220 worked out by hand.
const HYO = "9FZf8b9E7tZJZTaChmhHB";
const AKI = "_J6H3PpJrQQB8NnpbYUlW";
const camp3Kills = [
  ["2026-12-17T23:49:12Z", HYO, AKI], // after close: not counted
  ["2026-12-17T23:38:32Z", AKI, HYO],
  ["2026-12-17T23:33:30Z", AKI, HYO],
  ["2026-12-17T23:32:28Z", HYO, AKI],
  ["2026-12-17T23:28:01Z", AKI, HYO],
  ["2026-12-17T23:22:10Z", AKI, HYO],
  ["2026-12-17T23:20:04Z", HYO, AKI],
  ["2026-12-17T23:19:27Z", HYO, AKI],
  ["2026-12-17T23:16:30Z", HYO, AKI],
  ["2026-12-17T23:15:37Z", AKI, HYO],
  ["2026-12-17T23:09:48Z", AKI, HYO],
  ["2026-12-17T22:59:56Z", AKI, HYO],
  ["2026-12-17T22:30:35Z", HYO, AKI], // before open: not counted
].map(([killedAt, killerVillageId, victimVillageId]) => ({ killedAt, killerVillageId, victimVillageId, sector: 279 }));

test("camp 3: the report shows camp, fights and net for the camp hour", () => {
  const real = { ...cfg, ourVillageId: HYO };
  const stats = freshStats();
  const startsAt = Date.parse("2026-12-17T22:44:00Z");
  const camp = {
    n: 3, sector: 279, startsAt, endsAt: startsAt + 60 * MIN,
    samples: [[startsAt + 59 * MIN, 230, 0]],
    hp0: { our: 6400, their: 7600 },
  };
  const s = settle(real, stats, camp, guardRecord(real, camp, camp3Kills), { our: 6300, ourMax: 10000, their: 7280, theirMax: 10000 }, camp3Kills);
  assert.deepEqual(s.swing, { camp: 300, fights: -80, net: 220, kills: 4, deaths: 7 });
  const d = reportMessage(real, roster, stats, s, null).embeds[0].description;
  assert.match(d, /Camp \+300 · Fights −80 \(4 kills, 7 deaths\) · \*\*Net \+220\*\*/);
});

test("a lost camp and good fights still add up", () => {
  const stats = freshStats();
  const camp = { n: 5, sector: 1, startsAt: t[4], endsAt: t[4] + 60 * MIN, samples: [[t[4] + 59 * MIN, 10, 60]], hp0: { our: 5000, their: 5000 } };
  const s = settle(cfg, stats, camp, { kills: 0, losses: 0, top: {} }, { our: 4700, ourMax: 10000, their: 4600, theirMax: 10000 }, []);
  assert.deepEqual(s.swing, { camp: -300, fights: 400, net: 100, kills: 0, deaths: 0 });
  assert.match(reportMessage(cfg, roster, stats, s, null).embeds[0].description, /Camp −300 · Fights \+400 \(0 kills, 0 deaths\) · \*\*Net \+100\*\*/);
});

test("a camp first seen before this change has no swing line", () => {
  const stats = freshStats();
  const camp = { n: 2, sector: 1, startsAt: t[1], endsAt: t[1] + 60 * MIN, samples: [[t[1] + 59 * MIN, 50, 0]] };
  const s = settle(cfg, stats, camp, { kills: 0, losses: 0, top: {} }, { our: 1, ourMax: 1, their: 1, theirMax: 1 }, []);
  assert.equal(s.swing, null);
  assert.doesNotMatch(reportMessage(cfg, roster, stats, s, null).embeds[0].description, /Net/);
});

test("statsTick keeps the town halls from the camp's first read for the swing", async () => {
  const storage = memStorage();
  const posts = [];
  const env = { CAMP_WEBHOOK: "https://discord.com/api/webhooks/1/x" };
  const fetchImpl = async (url, init) => (posts.push(JSON.parse(init.body)), new Response("{}", { status: 200 }));
  const row = { id: "c9", sector: 512, startsAt: new Date(t[0]).toISOString(), endsAt: new Date(t[0] + 60 * MIN).toISOString(), attackerScore: 50, defenderScore: 0 };
  let open = true;
  let hp = [9000, 8000];
  const at = (m) => new Date(t[0] + m * MIN).toISOString();
  const game = {
    call: async (name) => {
      if (name === "war.getWarKills")
        return [
          { killedAt: at(20), killerVillageId: US, victimVillageId: "AKI", sector: 7 },
          { killedAt: at(30), killerVillageId: "AKI", victimVillageId: US, sector: 7 },
        ];
      return {
        camps: open ? [row] : [],
        "war.attackerWarHealth": hp[0],
        "war.attackerWarHealthMax": 10000,
        "war.defenderWarHealth": hp[1],
        "war.defenderWarHealthMax": 10000,
        "war.rules.campDamage": 300,
      };
    },
  };
  const live = [{ id: "c9", sector: 512, endsAt: row.endsAt }];
  await statsTick({ env, storage, game, roster, liveCamps: live, now: t[0] + 1 * MIN, fetchImpl });
  hp = [8990, 7990];
  await statsTick({ env, storage, game, roster, liveCamps: live, now: t[0] + 30 * MIN, fetchImpl });
  open = false;
  hp = [8980, 7650]; // camp win 300 + fights
  await statsTick({ env, storage, game, roster, liveCamps: [], now: t[0] + 61 * MIN, fetchImpl });
  assert.equal(posts.length, 1);
  assert.match(posts[0].embeds[0].description, /Camp \+300 · Fights \+30 \(1 kill, 1 death\) · \*\*Net \+330\*\*/);
});
