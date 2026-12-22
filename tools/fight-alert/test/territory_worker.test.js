// Runs the Worker's own one-minute alarm with the game, Discord and storage stood in.
import { test } from "node:test";
import assert from "node:assert/strict";
import real from "./fixtures_territory.json" with { type: "json" };
import { FightWatcher4 } from "../src/index.js";

const HOOK = "https://discord.com/api/webhooks/123456/abc-DEF";

async function minute(env) {
  const mem = new Map([["oauth", { access_token: "t", refresh_token: "r", expires_at: Date.now() + 3600000 }]]);
  const storage = {
    get: async (k) => structuredClone(mem.get(k)), put: async (k, v) => void mem.set(k, structuredClone(v)),
    delete: async (k) => void mem.delete(k), getAlarm: async () => 1, setAlarm: async (t) => void mem.set("alarm", t),
  };
  const live = structuredClone(real);
  const start = Date.now() - 2 * 60000;
  Object.assign(live.event, { startsAt: new Date(start).toISOString(), endsAt: new Date(start + 3600000).toISOString(), resolvedAt: null });
  live.scores = [];
  live.nextStartsAt = null;
  const calls = [];
  const old = globalThis.fetch;
  globalThis.fetch = async (url, init = {}) => {
    const u = String(url);
    if (u.includes("discord.com")) {
      calls.push(["discord", init.method, JSON.parse(init.body)]);
      return Response.json({ id: "1" });
    }
    if (u.endsWith("/api/mcp")) {
      const args = JSON.parse(init.body).params.arguments;
      calls.push(["game", args.endpointName]);
      return Response.json({ jsonrpc: "2.0", id: 1, result: { content: [{ type: "text", text: JSON.stringify(live) }] } });
    }
    throw new Error("offline in this test");
  };
  try {
    const w = new FightWatcher4({ storage }, { WATCH_USER_ID: "user_x", WATCH_NAME: "dauntless", CAMP_WEBHOOK: HOOK, PUSHER_KEY: "k", ...env });
    await w.alarm();
    const status = await (await w.fetch(new Request("https://do/status"))).json();
    return { calls, mem, status };
  } finally {
    globalThis.fetch = old;
  }
}

test("off: the alarm reads nothing from the game and posts nothing", async () => {
  for (const v of ["false", undefined, ""]) {
    const { calls, status, mem } = await minute({ TERRITORY_ENABLED: v });
    assert.deepEqual(calls, []);
    assert.equal(status.territory.enabled, false);
    assert.ok(mem.get("alarm") > Date.now());
  }
});

test("on: one read, one opening post, and the alarm is set again", async () => {
  const { calls, status, mem } = await minute({ TERRITORY_ENABLED: "true" });
  assert.deepEqual(calls.map((c) => c.slice(0, 2)), [["game", "territoryWar.getCurrent"], ["discord", "POST"]]);
  assert.match(calls[1][2].content, /open in Sector 1409/);
  assert.deepEqual(calls[1][2].allowed_mentions, { parse: [] });
  assert.equal(status.territory.last.ok, true);
  assert.equal(status.camps.enabled, false);
  assert.equal(status.camps.daily.enabled, false);
  assert.doesNotMatch(JSON.stringify(status), /abc-DEF/);
  assert.ok(mem.get("alarm") > Date.now());
});
