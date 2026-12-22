// Daily war room posts: a scheduled task builds the day's images and text and pushes them to the
// repo; the bot posts them to the war room webhook at the set Central time, with no pings.
//
// Off unless DAILY_ENABLED = "true". Reads only the public repo (raw.githubusercontent.com) and
// writes only to CAMP_WEBHOOK. Settings in camp_roster.json "daily":
//   source: raw URL of the folder that holds one subfolder per Central date and "final/"
//   postAt: "HH:MM" Central; graceMinutes: how long after postAt a late folder still posts
//   firstDate / lastDate: Central dates (YYYY-MM-DD) that get a daily post
// Each folder holds post.json and the files it names:
//   { "message": { Discord webhook body: content, embeds, components, flags },
//     "files": ["day1_board.png", ...] }   // up to 10 files, 10 MB each, 25 MB in all
// Files go up as attachments, so the message refers to them as attachment://<name>.
// "final/post.json" posts once, as soon as it appears, any time after firstDate.

import { webhookUrl } from "./camps.js";

const MIN = 60 * 1000;
const NAME_OK = /^[A-Za-z0-9][\w.-]{0,80}\.(png|gif|jpe?g|webp)$/i;
const FILE_MAX = 10 * 1024 * 1024;
const TOTAL_MAX = 25 * 1024 * 1024;
const COMPONENTS_V2 = 1 << 15;
const TRIES = 3;

export const freshDaily = () => ({ posted: {}, tries: {}, waiting: null, lastFinalCheck: 0, lastError: null });

/** Central date (YYYY-MM-DD) and minutes past Central midnight. */
export function central(now) {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat("en-US", {
      timeZone: "America/Chicago",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
    })
      .formatToParts(new Date(now))
      .map((p) => [p.type, p.value]),
  );
  return { date: `${parts.year}-${parts.month}-${parts.day}`, minutes: Number(parts.hour) * 60 + Number(parts.minute) };
}

/** Which folder, if any, is due this minute. */
export function dueFolder(cfg, state, now) {
  if (!cfg?.source) return null;
  const { date, minutes } = central(now);
  const [h, m] = String(cfg.postAt || "20:41").split(":").map(Number);
  const at = h * 60 + m;
  const grace = Number(cfg.graceMinutes ?? 120);
  if (state.posted[date] || (state.tries[date] || 0) >= TRIES) return null;
  if (cfg.firstDate && date < cfg.firstDate) return null;
  if (cfg.lastDate && date > cfg.lastDate) return null;
  if (minutes < at || minutes > at + grace) return null;
  return date;
}

/** Check post.json and its files; returns { message, files } or throws with a plain reason. */
export function checkPost(post) {
  if (!post || typeof post !== "object") throw new Error("post.json is not an object");
  const message = post.message;
  if (!message || typeof message !== "object") throw new Error("post.json has no message");
  const files = Array.isArray(post.files) ? post.files : [];
  if (files.length > 10) throw new Error("more than 10 files");
  for (const f of files) if (typeof f !== "string" || !NAME_OK.test(f)) throw new Error(`bad file name: ${String(f).slice(0, 60)}`);
  if (new Set(files).size !== files.length) throw new Error("a file is listed twice");
  const hasBody = message.content || message.embeds?.length || message.components?.length || files.length;
  if (!hasBody) throw new Error("message is empty");
  return { message, files };
}

/** Build the webhook request: JSON when there are no files, multipart otherwise. Never pings. */
export function buildRequest(env, message, files) {
  const target = webhookUrl(env.CAMP_WEBHOOK);
  if (!target) throw new Error(env.CAMP_WEBHOOK ? "CAMP_WEBHOOK is not a Discord webhook URL" : "CAMP_WEBHOOK is not set");
  const body = { username: env.CAMP_BOT_NAME || "Hyorin War Room", ...message, allowed_mentions: { parse: [] } };
  delete body.thread_name; // the war room is a text channel
  if (Number(body.flags || 0) & COMPONENTS_V2) target.searchParams.set("with_components", "true");
  if (!files.length) {
    return { url: target.toString(), init: { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) } };
  }
  body.attachments = files.map((f, i) => ({ id: i, filename: f.name }));
  const form = new FormData();
  form.append("payload_json", JSON.stringify(body));
  files.forEach((f, i) => form.append(`files[${i}]`, new Blob([f.bytes], { type: f.type }), f.name));
  return { url: target.toString(), init: { method: "POST", body: form } };
}

const typeOf = (name) =>
  /\.png$/i.test(name) ? "image/png" : /\.gif$/i.test(name) ? "image/gif" : /\.webp$/i.test(name) ? "image/webp" : "image/jpeg";

/** Fetch one folder and post it. Returns { ok, missing?, error? }. */
export async function postFolder(env, cfg, folder, fetchImpl = fetch) {
  const base = `${String(cfg.source).replace(/\/+$/, "")}/${folder}`;
  const bust = `?t=${Date.now()}`;
  const res = await fetchImpl(`${base}/post.json${bust}`);
  if (res.status === 404) return { ok: false, missing: true };
  if (!res.ok) return { ok: false, error: `post.json ${res.status}` };
  let post;
  try {
    post = JSON.parse(await res.text());
  } catch {
    return { ok: false, error: "post.json is not valid JSON" };
  }
  let checked;
  try {
    checked = checkPost(post);
  } catch (err) {
    return { ok: false, error: err.message };
  }
  const files = [];
  let total = 0;
  for (const name of checked.files) {
    const r = await fetchImpl(`${base}/${name}${bust}`);
    if (!r.ok) return { ok: false, missing: r.status === 404, error: `${name} ${r.status}` };
    const bytes = new Uint8Array(await r.arrayBuffer());
    if (bytes.length > FILE_MAX) return { ok: false, error: `${name} is over 10 MB` };
    total += bytes.length;
    files.push({ name, bytes, type: typeOf(name) });
  }
  if (total > TOTAL_MAX) return { ok: false, error: "files are over 25 MB together" };
  let req;
  try {
    req = buildRequest(env, checked.message, files);
  } catch (err) {
    return { ok: false, error: err.message };
  }
  let sent;
  try {
    sent = await fetchImpl(req.url, req.init);
  } catch (err) {
    return { ok: false, error: `could not reach Discord: ${err.message}` };
  }
  if (sent.ok) return { ok: true, files: files.length };
  const text = (await sent.text().catch(() => "")).replace(/\s+/g, " ").slice(0, 300);
  return { ok: false, error: `Discord ${sent.status} ${text}` };
}

/** One minute's work. */
export async function dailyTick({ env, storage, roster, now = Date.now(), fetchImpl = fetch }) {
  const cfg = roster.daily;
  if (!cfg?.source) return null;
  const state = { ...freshDaily(), ...((await storage.get("daily")) || {}) };
  const jobs = [];
  const folder = dueFolder(cfg, state, now);
  if (folder) jobs.push(folder);
  const started = !cfg.firstDate || central(now).date >= cfg.firstDate;
  if (started && !state.posted.final && (state.tries.final || 0) < TRIES && now - state.lastFinalCheck >= 10 * MIN) {
    state.lastFinalCheck = now;
    jobs.push("final");
  }
  for (const name of jobs) {
    let out;
    try {
      out = await postFolder(env, cfg, name, fetchImpl);
    } catch (err) {
      out = { ok: false, error: err.message };
    }
    if (out.ok) {
      state.posted[name] = new Date(now).toISOString();
      if (state.waiting === name) state.waiting = null;
    } else if (out.missing) {
      if (name !== "final") state.waiting = name;
    } else {
      state.tries[name] = (state.tries[name] || 0) + 1;
      state.lastError = `${name}: ${out.error}`;
    }
  }
  await storage.put("daily", state);
  return state;
}
