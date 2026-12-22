import { test } from "node:test";
import assert from "node:assert/strict";
import { campTimes, campNumber, pingIds, plan, campTick, headsUpMessage, liveMessage } from "../src/camps.js";
import realRoster from "../src/camp_roster.json" with { type: "json" };

const MIN = 60000;
const HINO = "111111111111111111";
const A = "222222222222222222";
const B = "333333333333333333";
const roster = {
  firstAt: 1797511446,
  intervalMinutes: 300,
  durationMinutes: 60,
  count: 34,
  people: { Sloth: { discordId: HINO }, Ann: { discordId: A }, Bo: { discordId: B }, Cy: { discordId: "" } },
  clearer: { person: "Sloth", skip: [10] },
  guards: { 3: ["Ann", "Bo", "Cy"], 4: [], 10: ["Ann"] },
};
const t = campTimes(roster);
const fresh = () => ({ headsUp: [], live: {}, observed: {} });

test("the real roster matches the war room post's 34 camps", () => {
  const times = campTimes(realRoster);
  assert.equal(times.length, 34);
  assert.equal(times[0] / 1000, 1797511446); // Thu Dec 17 6:44 AM CT
  assert.equal(times[1] / 1000, 1797529446); // 11:44 AM
  assert.equal(times[33] / 1000, 1798105446); // Thu Dec 24 3:44 AM
});

test("a live camp gets the number of the slot it starts in", () => {
  assert.equal(campNumber(roster, t[2]), 3);
  assert.equal(campNumber(roster, t[2] + 5 * MIN), 3);
  assert.equal(campNumber(roster, t[2] + 90 * MIN), null);
});

test("pings go to the clearer and that camp's guards, valid ids only, no duplicates", () => {
  assert.deepEqual(pingIds(roster, 3), [HINO, A, B]);
  assert.deepEqual(pingIds(roster, 4), [HINO]);
  assert.deepEqual(pingIds({ ...roster, guards: { 3: ["Sloth", "Ann", "Ann"] } }, 3), [HINO, A]);
});

test("a name with no id is shown in bold, not pinged", () => {
  const h = headsUpMessage(roster, 3, t[2]);
  assert.match(h.content, /\*\*Cy\*\*/);
  assert.ok(!h.allowed_mentions.users.includes(""));
});

test("a camp the clearer skips asks for anyone to clear and does not ping them", () => {
  const h = headsUpMessage(roster, 10, t[9]);
  assert.match(h.content, /No clearer signed up/);
  assert.deepEqual(h.allowed_mentions.users, [A]);
});

test("the real roster names a clearer and has no stray names", () => {
  for (const g of Object.values(realRoster.guards)) {
    for (const name of g) assert.ok(realRoster.people[name], `unknown name ${name}`);
  }
  assert.ok(realRoster.people[realRoster.clearer.person]);
});

test("messages ping only the listed users, never roles or everyone", () => {
  const h = headsUpMessage(roster, 3, t[2]);
  assert.deepEqual(h.allowed_mentions, { parse: [], users: [HINO, A, B] });
  assert.match(h.content, /Camp 3 opens/);
  const l = liveMessage(roster, 3, 512, t[2] + 60 * MIN);
  assert.match(l.content, /Camp 3 is live in Sector 512/);
  assert.match(l.content, new RegExp(`<@${A}> <@${B}>`));
  const nobody = headsUpMessage(roster, 4, t[3]);
  assert.match(nobody.content, /Nobody has signed up/);
});

test("heads-up for camp 1 goes out 10 minutes early, once", () => {
  assert.equal(plan(roster, fresh(), [], t[0] - 11 * MIN).length, 0);
  const p = plan(roster, fresh(), [], t[0] - 9 * MIN);
  assert.deepEqual(p.map((x) => [x.kind, x.n]), [["headsUp", 1]]);
  assert.equal(plan(roster, { ...fresh(), headsUp: [1] }, [], t[0] - 9 * MIN).length, 0);
});

test("later heads-ups wait until the previous camp opened on schedule", () => {
  assert.equal(plan(roster, fresh(), [], t[1] - 5 * MIN).length, 0);
  const held = { ...fresh(), observed: { 1: t[0] } };
  assert.deepEqual(plan(roster, held, [], t[1] - 5 * MIN).map((x) => x.n), [2]);
  const drifted = { ...fresh(), observed: { 1: t[0] + 40 * MIN } };
  assert.equal(plan(roster, drifted, [], t[1] - 5 * MIN).length, 0);
});

test("a new live camp is announced once, with its sector", () => {
  const camp = { id: "c1", sector: 512, endsAt: new Date(t[2] + 60 * MIN).toISOString() };
  const p = plan(roster, fresh(), [camp], t[2] + MIN);
  assert.equal(p.length, 1);
  assert.equal(p[0].n, 3);
  assert.equal(plan(roster, { ...fresh(), live: { c1: 3 } }, [camp], t[2] + 2 * MIN).length, 0);
});

const memStorage = () => {
  const m = new Map();
  return { get: async (k) => m.get(k), put: async (k, v) => m.set(k, v) };
};

test("campTick reads camps, posts to the webhook and records the camp", async () => {
  const posts = [];
  const env = { CAMP_WEBHOOK: "https://discord.com/api/webhooks/123/abc" };
  const camp = { id: "c1", sector: 512, endsAt: new Date(t[0] + 60 * MIN).toISOString() };
  const game = { signedIn: async () => true, call: async (name) => (assert.equal(name, "war.getWarCampNotices"), [camp]) };
  const fetchImpl = async (url, init) => {
    posts.push({ url, body: JSON.parse(init.body) });
    return new Response("{}", { status: 200 });
  };
  const storage = memStorage();
  const s = await campTick({ env, storage, game, roster, now: t[0] + MIN, fetchImpl });
  assert.equal(posts.length, 1);
  assert.match(posts[0].url, /^https:\/\/discord\.com\/api\/webhooks\/123\/abc\?wait=true$/);
  assert.match(posts[0].body.content, /Camp 1 is live in Sector 512/);
  assert.equal(s.observed["1"], t[0]);
  assert.equal(s.live.c1, 1);
  await campTick({ env, storage, game, roster, now: t[0] + 2 * MIN, fetchImpl });
  assert.equal(posts.length, 1);
});

test("campTick retries a live ping next minute when Discord is busy", async () => {
  let calls = 0;
  const env = { CAMP_WEBHOOK: "https://discord.com/api/webhooks/123/abc" };
  const camp = { id: "c1", sector: 9, endsAt: new Date(t[0] + 60 * MIN).toISOString() };
  const game = { signedIn: async () => true, call: async () => [camp] };
  const fetchImpl = async () => (calls++, new Response("busy", { status: calls <= 2 ? 503 : 200 }));
  const storage = memStorage();
  let s = await campTick({ env, storage, game, roster, now: t[0] + MIN, fetchImpl });
  assert.equal(s.live.c1, undefined);
  s = await campTick({ env, storage, game, roster, now: t[0] + 2 * MIN, fetchImpl });
  assert.equal(s.live.c1, 1);
});

test("campTick without a game sign-in still sends the heads-up and reads nothing", async () => {
  const posts = [];
  const env = { CAMP_WEBHOOK: "https://discord.com/api/webhooks/123/abc" };
  const game = { signedIn: async () => false, call: async () => assert.fail("no game call without sign-in") };
  const fetchImpl = async (url, init) => (posts.push(JSON.parse(init.body)), new Response("{}"));
  const s = await campTick({ env, storage: memStorage(), game, roster, now: t[0] - 5 * MIN, fetchImpl });
  assert.equal(posts.length, 1);
  assert.match(posts[0].content, /Camp 1 opens/);
  assert.match(s.lastError, /not signed in/);
});

test("an uncontested camp gets no heads-up and a plain live post with no pings", () => {
  const r = { ...roster, uncontested: [10] };
  const observed = { 9: t[8] };
  assert.equal(plan(r, { ...fresh(), observed }, [], t[9] - 5 * MIN).length, 0);
  const l = liveMessage(r, 10, 777, t[9] + 60 * MIN);
  assert.match(l.content, /Camp 10 is live in Sector 777/);
  assert.match(l.content, /aren't contesting/);
  assert.doesNotMatch(l.content, /<@/);
  assert.deepEqual(l.allowed_mentions, { parse: [], users: [] });
});

test("the real roster leaves the 2 to 6 AM Central camps uncontested", () => {
  assert.deepEqual(realRoster.uncontested, [5, 10, 15, 20, 29, 34]);
});

test("one ping per camp: after the heads-up pinged, the live post names people but pings nobody", () => {
  const camp = { id: "c3", sector: 512, endsAt: new Date(t[2] + 60 * MIN).toISOString() };
  const observed = { 2: t[1] };
  const withHeadsUp = plan(roster, { ...fresh(), headsUp: [3], observed }, [camp], t[2] + MIN);
  const live = withHeadsUp.find((x) => x.kind === "live").message;
  assert.match(live.content, new RegExp(`<@${A}> <@${B}>`));
  assert.deepEqual(live.allowed_mentions, { parse: [], users: [] });
  // No heads-up went out for this camp, so the live post pings.
  const noHeadsUp = plan(roster, { ...fresh(), observed }, [camp], t[2] + MIN).find((x) => x.kind === "live").message;
  assert.deepEqual(noHeadsUp.allowed_mentions.users, [HINO, A, B]);
});
