// War-post route: forwards one war card (a Discord Components V2 message) and up to two
// files to the Discord webhook kept in the Worker secret WAR_WEBHOOK.
//
// It is separate from the fight alert and shares nothing with it but the access key.
// The webhook URL is never returned, logged or echoed; only Discord's status, the new
// message id and Discord's error text come back.

const MAX_FILES = 2;
const FILE_NAME = /^[\w.-]{1,80}\.(png|gif|mp4|jpe?g|webp)$/i;
const COMPONENTS_V2 = 1 << 15; // 32768

const fail = (status, error) => Response.json({ ok: false, status, error }, { status });

/** Check the stored webhook is a Discord webhook URL; returns a URL or null. */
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
  u.searchParams.set("wait", "true"); // so Discord answers with the new message (its id)
  u.searchParams.set("with_components", "true");
  return u;
}

/** POST multipart: payload_json + up to 2 files. Returns {ok, status, id, error}. */
export async function warPost(request, env, fetchImpl = fetch) {
  const target = webhookUrl(env.WAR_WEBHOOK);
  if (!env.WAR_WEBHOOK) return fail(503, "WAR_WEBHOOK is not set on the Worker");
  if (!target) return fail(503, "WAR_WEBHOOK is not a Discord webhook URL");
  let form;
  try {
    form = await request.formData();
  } catch {
    return fail(400, "send multipart/form-data with payload_json and up to 2 files");
  }
  let payload;
  try {
    payload = JSON.parse(String(form.get("payload_json") ?? ""));
  } catch {
    return fail(400, "payload_json is missing or not JSON");
  }
  if (!payload || typeof payload !== "object" || !((payload.flags ?? 0) & COMPONENTS_V2)) {
    return fail(400, "payload_json must be a Components V2 message (flags 32768)");
  }
  const files = [];
  for (const [field, value] of form.entries()) {
    if (field === "payload_json") continue;
    if (typeof value === "string") return fail(400, `field ${field} is not a file`);
    if (!FILE_NAME.test(value.name || "")) return fail(400, `file name not allowed: ${value.name || "(none)"}`);
    files.push(value);
  }
  if (files.length > MAX_FILES) return fail(400, `at most ${MAX_FILES} files`);
  const out = new FormData();
  out.append("payload_json", JSON.stringify(payload));
  files.forEach((f, i) => out.append(`files[${i}]`, f, f.name));
  let res;
  try {
    res = await fetchImpl(target.toString(), { method: "POST", body: out });
  } catch (err) {
    return fail(502, `could not reach Discord: ${err.message}`);
  }
  const text = await res.text();
  let body = null;
  try {
    body = JSON.parse(text);
  } catch {}
  if (res.ok) {
    return Response.json({ ok: true, status: res.status, id: body?.id ?? null, files: files.map((f) => f.name) });
  }
  const detail = body
    ? [body.message, body.errors ? JSON.stringify(body.errors) : ""].filter(Boolean).join(" ")
    : text;
  return Response.json(
    { ok: false, status: res.status, id: null, error: detail.replace(/\s+/g, " ").slice(0, 600) },
    { status: 502 },
  );
}
