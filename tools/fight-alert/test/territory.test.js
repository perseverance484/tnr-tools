import { test } from "node:test";
import assert from "node:assert/strict";
import real from "./fixtures_territory.json" with { type: "json" };
import { SETTINGS, readWar, standings, openingText, resultText, headsUpText, territoryTick } from "../src/territory.js";

const MIN = 60000;
const HOOK = "https://discord.com/api/webhooks/123456/abc-DEF";
const US = SETTINGS.us.id;
const THEM = "village:clh4d6sha0018tb0hrer16kv5";

/** The game: Territory Wars that open on the minute tick, as syncTerritoryWars does. */
class FakeGame {
  constructor(wars) {
    this.wars = wars; // { id, sector, start, end, resolved, points(min) -> {id:[name,pts]}, }
    this.reads = 0;
    this.calls = new Set();
    this.in = true;
    this.fail = false;
  }
  async signedIn() {
    return this.in;
  }
  async call(name) {
    this.reads += 1;
    this.calls.add(name);
    if (this.fail) throw new Error("game 503");
    const w = [...this.wars].reverse().find((x) => x.start <= this.now);
    const over = this.now >= w.end + (w.settleDelay || 0);
    const pts = w.points(Math.floor((Math.min(this.now, w.end) - w.start) / MIN));
    const best = Math.max(0, ...Object.values(pts).map((p) => p[1]));
    return {
      event: { id: w.id, sector: w.sector, startsAt: new Date(w.start).toISOString(), endsAt: new Date(w.start + 60 * MIN).toISOString(), resolvedAt: over ? new Date(w.end).toISOString() : null },
      scores: Object.entries(pts).map(([id, [n, p]]) => ({ warId: w.id, competitorId: id, name: n, points: p, rewarded: over && p > 0 && p === best })),
      nextStartsAt: over || this.now >= w.start + 60 * MIN ? new Date(w.end + 300 * MIN).toISOString() : null,
    };
  }
}

/** Discord: keeps the channel as people would see it. */
class FakeDiscord {
  constructor() {
    this.channel = new Map();
    this.log = [];
    this.next = 1;
    this.refuse = null;
    this.fetch = async (url, init) => {
      const body = init.body ? JSON.parse(init.body) : null;
      const u = new URL(url);
      const id = u.pathname.split("/messages/")[1];
      const status = this.refuse?.(init.method, id) || 0;
      this.log.push({ method: init.method, id, body, status, at: this.now });
      if (status) return new Response("{}", { status });
      if (init.method === "POST") {
        assert.equal(u.searchParams.get("wait"), "true");
        const mid = String(this.next++);
        this.channel.set(mid, body.content);
        return Response.json({ id: mid });
      }
      if (!this.channel.has(id)) return new Response("{}", { status: 404 });
      if (init.method === "PATCH") this.channel.set(id, body.content);
      else {
        this.channel.delete(id);
        return new Response(null, { status: 204 });
      }
      return Response.json({ id });
    };
  }
  sent(method) {
    return this.log.filter((x) => x.method === method && !x.status);
  }
}

function rig(wars, env = {}) {
  const mem = new Map();
  const storage = { get: async (k) => structuredClone(mem.get(k)), put: async (k, v) => void mem.set(k, structuredClone(v)) };
  const game = new FakeGame(wars);
  const discord = new FakeDiscord();
  const run = async (from, to) => {
    for (let now = from; now <= to; now += MIN) {
      game.now = discord.now = now;
      await territoryTick({ env: { CAMP_WEBHOOK: HOOK, ...env }, storage, game, now, fetchImpl: discord.fetch });
    }
  };
  return { mem, game, discord, run };
}

const war = (id, start, points, extra = {}) => ({ id, sector: 1409, start, end: start + 60 * MIN, points, ...extra });
const quietScore = () => ({});
const T0 = Date.parse("2026-12-22T00:45:48.516Z"); // the real one, 6:45 PM Central
const realPoints = (m) => ({
  ...(m >= 12 ? { [THEM]: ["Tsukimori", m >= 30 ? 20 : 15] } : {}),
  ...(m >= 21 ? { [US]: ["Hyorin", 10] } : {}),
  ...(m >= 40 ? { "village:fofe-im05F7BJsI6Szn87": ["Akasumi", 5] } : {}),
});

test("the game's real answer for the last Territory War reads and words correctly", () => {
  const w = readWar(real);
  assert.equal(w.sector, 1409);
  assert.equal(standings(w.scores), "Tsukimori 20 · **Hyorin 10** · Akasumi 5");
  assert.equal(
    resultText(w),
    "🏁 **Tsukimori won the Territory War in Sector 1409.**\n**Final score:** Tsukimori 20 · **Hyorin 10** · Akasumi 5\nHyorin finished 10 points behind.\nNext one opens <t:1797921948:R>, at <t:1797921948:t>.",
  );
});

for (const [label, at] of [["evening", T0], ["12:45 AM", Date.parse("2026-12-22T06:45:48.516Z")]]) {
  test(`${label}: heads-up, opening, result; one message left and no pings`, async () => {
    const r = rig([war("prev", at - 360 * MIN, quietScore), war("real", at, realPoints)]);
    await r.run(at - 200 * MIN + 5000, at + 70 * MIN);
    const posts = r.discord.sent("POST");
    assert.equal(posts.length, 2);
    assert.match(posts[0].body.content, /^⏰ \*\*Territory War opens/);
    assert.ok(at - posts[0].at <= 10 * MIN && at - posts[0].at > 8 * MIN);
    assert.match(posts[1].body.content, /open in Sector 1409/);
    assert.ok(posts[1].at - at < 2 * MIN);
    for (const p of [...posts, ...r.discord.sent("PATCH")]) {
      assert.deepEqual(p.body.allowed_mentions, { parse: [] });
      assert.doesNotMatch(p.body.content, /<@|@everyone|@here/);
    }
    assert.equal(r.discord.channel.size, 1);
    assert.match([...r.discord.channel.values()][0], /Tsukimori won the Territory War in Sector 1409/);
    assert.deepEqual([...r.game.calls], ["territoryWar.getCurrent"]);
  });
}

test("no game reads between wars, and about 30 per war", async () => {
  const r = rig([war("prev", T0 - 360 * MIN, quietScore), war("w", T0, realPoints)]);
  await r.run(T0 - 299 * MIN, T0 - 299 * MIN); // first read
  assert.equal(r.game.reads, 1);
  await r.run(T0 - 298 * MIN, T0 - 11 * MIN);
  assert.equal(r.game.reads, 1);
  await r.run(T0 - 10 * MIN, T0 + 290 * MIN);
  assert.ok(r.game.reads < 40, `${r.game.reads} reads`);
});

test("hitting 400 early ends it early, and the next opening follows the early end", async () => {
  const early = war("e", T0, (m) => ({ [US]: ["Hyorin", Math.min(400, m * 20)] }), { end: T0 + 20 * MIN });
  const r = rig([war("prev", T0 - 360 * MIN, quietScore), early, war("n", T0 + 321 * MIN, quietScore)]);
  await r.run(T0 - 30 * MIN, T0 + 25 * MIN);
  const text = [...r.discord.channel.values()][0];
  assert.match(text, /🏆 \*\*Hyorin won/);
  assert.match(text, new RegExp(`<t:${Math.floor((T0 + 320 * MIN) / 1000)}:R>`));
  assert.match(text, new RegExp(`XP until <t:${Math.floor((T0 + 80 * MIN) / 1000)}:t>`));
  await r.run(T0 + 26 * MIN, T0 + 325 * MIN);
  assert.equal(r.discord.sent("POST").filter((p) => /open in Sector/.test(p.body.content)).length, 2);
});

test("a result is only posted once the game has settled it", async () => {
  const late = war("l", T0, realPoints, { settleDelay: 4 * MIN });
  const r = rig([war("prev", T0 - 360 * MIN, quietScore), late]);
  await r.run(T0 - 5 * MIN, T0 + 63 * MIN);
  assert.ok(![...r.discord.channel.values()].some((t) => /won the Territory War|is over/.test(t)));
  await r.run(T0 + 64 * MIN, T0 + 67 * MIN);
  assert.equal([...r.discord.channel.values()].length, 1);
  assert.match([...r.discord.channel.values()][0], /Tsukimori won/);
});

test("turned on after one ended: nothing about the old one; on with 10 minutes left: waits for the next", async () => {
  const r = rig([war("w", T0, realPoints)]);
  await r.run(T0 + 70 * MIN, T0 + 100 * MIN);
  assert.equal(r.discord.log.length, 0);
  const r2 = rig([war("w", T0, realPoints)]);
  await r2.run(T0 + 50 * MIN, T0 + 100 * MIN);
  assert.equal(r2.discord.log.length, 0);
});

test("Discord down at opening: tried again next minute, posted once", async () => {
  const r = rig([war("prev", T0 - 360 * MIN, quietScore), war("w", T0, quietScore)]);
  await r.run(T0 - 5 * MIN, T0 - MIN);
  r.discord.refuse = (m) => (r.discord.now < T0 + 3 * MIN && m === "POST" ? 503 : 0);
  await r.run(T0, T0 + 6 * MIN);
  const open = r.discord.sent("POST").filter((p) => /open in Sector/.test(p.body.content));
  assert.equal(open.length, 1);
});

test("someone deletes the post: it stays deleted and nothing new is posted", async () => {
  const r = rig([war("prev", T0 - 360 * MIN, quietScore), war("w", T0, realPoints)]);
  await r.run(T0 - 5 * MIN, T0 + 5 * MIN);
  for (const id of [...r.discord.channel.keys()]) r.discord.channel.delete(id);
  const before = r.discord.sent("POST").length;
  await r.run(T0 + 6 * MIN, T0 + 70 * MIN);
  assert.equal(r.discord.sent("POST").length, before);
});

test("signed out or the game down: nothing posts, the reason is kept, and it recovers", async () => {
  const r = rig([war("prev", T0 - 360 * MIN, quietScore), war("w", T0, realPoints)]);
  r.game.in = false;
  await r.run(T0, T0 + 2 * MIN);
  assert.match(r.mem.get("territory").lastError, /not signed in/);
  r.game.in = true;
  r.game.fail = true;
  await r.run(T0 + 3 * MIN, T0 + 4 * MIN);
  assert.match(r.mem.get("territory").lastError, /game 503/);
  assert.equal(r.discord.log.length, 0);
  r.game.fail = false;
  await r.run(T0 + 5 * MIN, T0 + 6 * MIN);
  assert.equal(r.discord.sent("POST").length, 1);
  assert.equal(r.mem.get("territory").lastError, null);
});

test("the webhook address never reaches the saved state", async () => {
  const r = rig([war("prev", T0 - 360 * MIN, quietScore), war("w", T0, realPoints)]);
  const real = r.discord.fetch;
  r.discord.fetch = async (url) => {
    throw new TypeError(`fetch failed for ${url}`);
  };
  await r.run(T0, T0 + 2 * MIN);
  assert.doesNotMatch(JSON.stringify(r.mem.get("territory")), /abc-DEF/);
  r.discord.fetch = real;
});

const w = (scores, extra = {}) => ({
  id: "x", sector: 512, startsAt: T0, endsAt: T0 + 60 * MIN, resolvedAt: null, nextAt: null,
  scores: scores.map(([id, name, points, won]) => ({ id, name, points, won: !!won })), ...extra,
});

test("results: ties, no score, us missing", () => {
  const over = { resolvedAt: T0 + 60 * MIN, nextAt: T0 + 360 * MIN };
  assert.match(resultText(w([[US, "Hyorin", 10, 1], [THEM, "Tsukimori", 10, 1]], over)), /Hyorin tied for the win in Sector 512, with Tsukimori/);
  assert.match(resultText(w([], over)), /Nobody won it/);
  assert.match(resultText(w([[THEM, "Tsukimori", 10, 1]], over)), /Hyorin didn't score/);
});

test("a clan name cannot format the post, ping anyone or add a link", () => {
  const res = structuredClone(real);
  res.scores[0].name = "@everyone **[x](http://a.b)** <@&1>";
  const t = resultText(readWar(res));
  assert.doesNotMatch(t, /@everyone|\]\(|<@/);
});

test("every post fits Discord and says nothing the game doesn't", () => {
  const long = w(Array.from({ length: 12 }, (_, i) => [i === 11 ? US : `clan:${i}`, i === 11 ? "Hyorin" : "N".repeat(60), 390 - i]));
  for (const t of [headsUpText(T0), openingText(long)]) assert.ok(t.length < 2000);
  assert.match(openingText(long), /\*\*Hyorin 379\*\*/);
});
