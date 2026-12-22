import { test } from "node:test";
import assert from "node:assert/strict";
import { central, dueFolder, checkPost, buildRequest, dailyTick, freshDaily } from "../src/daily.js";
import realRoster from "../src/camp_roster.json" with { type: "json" };

const HOOK = "https://discord.com/api/webhooks/123456789012345678/abcDEF_-123";
const SRC = "https://raw.example/daily";
const cfg = { source: SRC, postAt: "20:41", graceMinutes: 120, firstDate: "2026-12-17", lastDate: "2026-12-23" };
// 8:41 PM Central on Dec 17 (CST, UTC-6) is 02:41Z on Dec 18.
const AT = Date.parse("2026-12-18T02:41:00Z");
const MIN = 60000;

const memStorage = () => {
  const m = new Map();
  return { get: async (k) => m.get(k), put: async (k, v) => void m.set(k, structuredClone(v)) };
};

/** A fake repo plus a fake Discord. files: { "2026-12-17/post.json": "...", ... } */
function fakeNet(files, discordStatus = 200) {
  const sent = [];
  const reads = [];
  const fetchImpl = async (url, init) => {
    if (url.startsWith("https://discord.com/")) {
      sent.push({ url, init });
      return new Response(discordStatus < 300 ? "{}" : "nope", { status: discordStatus });
    }
    const path = url.slice(SRC.length + 1).replace(/\?.*$/, "");
    reads.push(path);
    if (!(path in files)) return new Response("404", { status: 404 });
    return new Response(files[path], { status: 200 });
  };
  return { fetchImpl, sent, reads };
}

const day1 = {
  "2026-12-17/post.json": JSON.stringify({
    message: { content: "Day 1 in the war room", embeds: [{ title: "Day 1", image: { url: "attachment://day1.png" } }] },
    files: ["day1.png"],
  }),
  "2026-12-17/day1.png": "PNGDATA",
};

test("Central date and time follow the Chicago clock", () => {
  assert.deepEqual(central(AT), { date: "2026-12-17", minutes: 20 * 60 + 41 });
});

test("a day's folder is due from 8:41 PM Central for two hours, inside the war's dates", () => {
  const s = freshDaily();
  assert.equal(dueFolder(cfg, s, AT - MIN), null);
  assert.equal(dueFolder(cfg, s, AT), "2026-12-17");
  assert.equal(dueFolder(cfg, s, AT + 120 * MIN), "2026-12-17");
  assert.equal(dueFolder(cfg, s, AT + 121 * MIN), null);
  assert.equal(dueFolder(cfg, s, AT - 24 * 60 * MIN), null); // Dec 16, before the war's first day
  assert.equal(dueFolder(cfg, { ...s, posted: { "2026-12-17": "x" } }, AT), null);
  assert.equal(dueFolder(cfg, s, Date.parse("2026-12-25T02:41:00Z")), null); // after lastDate
});

test("post.json is checked before anything is sent", () => {
  assert.throws(() => checkPost({}), /no message/);
  assert.throws(() => checkPost({ message: {} }), /empty/);
  assert.throws(() => checkPost({ message: { content: "x" }, files: ["../secret.png"] }), /bad file name/);
  assert.throws(() => checkPost({ message: { content: "x" }, files: ["a.txt"] }), /bad file name/);
  assert.throws(() => checkPost({ message: { content: "x" }, files: Array.from({ length: 11 }, (_, i) => `f${i}.png`) }), /more than 10/);
  assert.deepEqual(checkPost({ message: { content: "x" }, files: ["day_1-top.gif"] }).files, ["day_1-top.gif"]);
});

test("the request never pings and sends files as attachments", async () => {
  const req = buildRequest({ CAMP_WEBHOOK: HOOK }, { content: "<@&1> hi", allowed_mentions: { parse: ["everyone", "roles"] }, thread_name: "x" }, [
    { name: "a.png", bytes: new Uint8Array([1, 2]), type: "image/png" },
  ]);
  const payload = JSON.parse(req.init.body.get("payload_json"));
  assert.deepEqual(payload.allowed_mentions, { parse: [] });
  assert.equal(payload.thread_name, undefined);
  assert.deepEqual(payload.attachments, [{ id: 0, filename: "a.png" }]);
  assert.equal(req.init.body.get("files[0]").name, "a.png");
  assert.match(req.url, /wait=true/);
  assert.doesNotMatch(req.url, /with_components/);
  const v2 = buildRequest({ CAMP_WEBHOOK: HOOK }, { flags: 32768, components: [{ type: 17 }] }, []);
  assert.match(v2.url, /with_components=true/);
  assert.equal(JSON.parse(v2.init.body).allowed_mentions.parse.length, 0);
  assert.throws(() => buildRequest({}, { content: "x" }, []), /not set/);
});

test("the day's post goes out once at 8:41 PM Central", async () => {
  const storage = memStorage();
  const net = fakeNet(day1);
  const env = { CAMP_WEBHOOK: HOOK };
  await dailyTick({ env, storage, roster: { daily: cfg }, now: AT - MIN, fetchImpl: net.fetchImpl });
  assert.equal(net.sent.length, 0);
  const s = await dailyTick({ env, storage, roster: { daily: cfg }, now: AT, fetchImpl: net.fetchImpl });
  assert.equal(net.sent.length, 1);
  assert.ok(s.posted["2026-12-17"]);
  await dailyTick({ env, storage, roster: { daily: cfg }, now: AT + MIN, fetchImpl: net.fetchImpl });
  assert.equal(net.sent.length, 1);
});

test("a late folder posts when it shows up inside the two hours", async () => {
  const storage = memStorage();
  const files = {};
  const net = fakeNet(files);
  const env = { CAMP_WEBHOOK: HOOK };
  let s = await dailyTick({ env, storage, roster: { daily: cfg }, now: AT, fetchImpl: net.fetchImpl });
  assert.equal(s.waiting, "2026-12-17");
  Object.assign(files, day1);
  s = await dailyTick({ env, storage, roster: { daily: cfg }, now: AT + 30 * MIN, fetchImpl: net.fetchImpl });
  assert.equal(net.sent.length, 1);
  assert.equal(s.waiting, null);
});

test("a broken post stops after three tries and says why", async () => {
  const storage = memStorage();
  const net = fakeNet({ "2026-12-17/post.json": "{not json" });
  const env = { CAMP_WEBHOOK: HOOK };
  for (let i = 0; i < 5; i++) await dailyTick({ env, storage, roster: { daily: cfg }, now: AT + i * MIN, fetchImpl: net.fetchImpl });
  const s = await storage.get("daily");
  assert.equal(s.tries["2026-12-17"], 3);
  assert.match(s.lastError, /not valid JSON/);
  assert.equal(net.sent.length, 0);
});

test("the final post goes out once, whenever it appears", async () => {
  const storage = memStorage();
  const files = {};
  const net = fakeNet(files);
  const env = { CAMP_WEBHOOK: HOOK };
  const noon = Date.parse("2026-12-23T18:00:00Z");
  await dailyTick({ env, storage, roster: { daily: cfg }, now: noon, fetchImpl: net.fetchImpl });
  files["final/post.json"] = JSON.stringify({ message: { content: "Final standings" } });
  await dailyTick({ env, storage, roster: { daily: cfg }, now: noon + 5 * MIN, fetchImpl: net.fetchImpl }); // checks every 10 min
  assert.equal(net.sent.length, 0);
  await dailyTick({ env, storage, roster: { daily: cfg }, now: noon + 10 * MIN, fetchImpl: net.fetchImpl });
  assert.equal(net.sent.length, 1);
  await dailyTick({ env, storage, roster: { daily: cfg }, now: noon + 30 * MIN, fetchImpl: net.fetchImpl });
  assert.equal(net.sent.length, 1);
});

test("the real roster points at this war's daily folder", () => {
  assert.match(realRoster.daily.source, /^https:\/\/raw\.githubusercontent\.com\/perseverance484\/tnr-tools\/claude\/project-thread-z9bcgb\//);
  assert.equal(realRoster.daily.postAt, "20:41");
});
