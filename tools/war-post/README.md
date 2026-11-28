# War post

Posts a war update card to the war channel's Discord webhook.

- **Route:** `POST https://tnr-fight-alert.perseverance484.workers.dev/war/post`, header
  `x-access-key: <NTFY_TOPIC secret>`, `multipart/form-data` with `payload_json` (a Components V2
  message, `flags: 32768`) and up to 2 files (`war_hp_header.png`, `highlight.gif` or `.mp4`).
  The Worker forwards it to the webhook in its secret `WAR_WEBHOOK` with `?wait=true&with_components=true`
  and answers `{ok, status, id, files}` or `{ok:false, status, error}` (Discord's error text). It never
  returns or logs the webhook URL.
- **Secrets:** `WAR_WEBHOOK` (the Discord webhook URL) is added by the owner in the Cloudflare
  dashboard, on the `tnr-fight-alert` Worker, as a Secret. Deploys keep it. The access key is the
  existing `NTFY_TOPIC` secret, already in GitHub and the Worker.
- **Calling it from a Claude session:** sessions can't reach workers.dev, so the call goes through
  the `war-post` workflow. Put `payload.json` (from `war_card.py`) and the media in
  `tools/war-post/outbox/`, then commit and push to a `claude/**` branch. **The push posts
  publicly**: push only after the director's go. A push where `payload.json` didn't change posts
  nothing. The run log shows Discord's status and the message id.
