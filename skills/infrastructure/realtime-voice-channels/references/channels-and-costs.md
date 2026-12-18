# Channels, plugins and costs (Hermes v0.23.x)

## Hermes curated voice / telephony plugins

Confirm live with `hermes plugins search <topic>` / `hermes plugins info <name>` \u2014
the catalog moves.

- **`livetalk`** \u2014 realtime duplex voice in the **desktop app**; providers
  **Gemini Live / ElevenLabs Realtime / Grok Voice**; the voice model answers small
  talk and delegates real work to a Hermes session through a `talk` tool. Env:
  `GOOGLE_API_KEY` *or* `ELEVENLABS_API_KEY` *or* `XAI_API_KEY`. Requires Hermes
  `>=0.23.0`. \u2190 the laptop + mic + Gemini path.
  - **The desktop app is not shipped prebuilt on Linux.** `apps/desktop` has no
    `release/`, `dist/` or `node_modules` until `hermes desktop` runs it
    (`pnpm install` + Electron packaging \u2014 minutes, not seconds). Ubuntu with a
    Wayland session and pnpm installed builds fine; check for the build before
    promising the desktop-only plugins (`livetalk`, `hermes-live-voice`) can run.
- **`hermes-talk`** \u2014 realtime voice in **terminal, Discord, dashboard and
  Desktop**; also **Phone mode** (calls via Dograh) and a Twilio + Gemini Live
  server; Discord auto-join to the operator's VC. Requires `>=0.23.0`. Caveat: its
  subscription GPT-Live lane drives an undocumented chatgpt.com endpoint, outside
  the vendor's published terms.
  - **Desktop entry point is a Talk button** (top bar + beside the composer), not a
    slash command; it attaches the open conversation, so that chat needs at least
    one message. Lanes: OpenAI Realtime (ChatGPT subscription via
    `hermes auth add openai-codex`), xAI Grok (`XAI_API_KEY`), Gemini Live (literal
    `GEMINI_API_KEY` \u2014 NOT satisfied by `GOOGLE_API_KEY`). All separate from
    `tts.provider`: the configured Edge/ElevenLabs voice does not apply to Talk.
  - **Discord lane**: the bot joins only when invoked — it never moves itself. `/talk
    join` borrows the host's existing connection (make one with the built-in `/voice
    join` first) or, with `TALK_DISCORD_AUTO_JOIN=on` and the caller listed in
    `TALK_DISCORD_OPERATOR_USER_IDS`, joins the caller's channel itself. An empty
    operator list refuses everyone and also denies every state-changing Talk tool.
    Confirm readiness with `hermes talk doctor`; `/talk` is registered as a plugin
    slash command (full-parity form is `/talk core join` — plain `/talk join` starts the
    limited legacy mode; see SKILL.md).
  - **The Gemini lane's voice/language knobs are NOT the OpenAI ones**:
    `TALK_GEMINI_VOICE` (values `Puck Charon Kore Fenrir Aoede`, default `Puck`;
    `Kore`/`Aoede` are the female picks) and `TALK_GEMINI_MODEL` (default
    `gemini-3.1-flash-live-preview`). `TALK_VOICE` is validated against the OpenAI
    roster only, so setting it does nothing here. Reply language is the live-read plugin
    setting `plugins.entries.hermes-talk.settings.voice_language` (`Spanish` → `es`) or
    `TALK_REPLY_LANGUAGE`. Reminder: the Discord lane refuses the Gemini provider by
    design, so this serves the terminal/Desktop paths only.
- **`hermes-live-voice`** (Synero) \u2014 desktop full-duplex via GPT-Live-1 on the
  Codex/ChatGPT subscription or an OpenAI key.
- **`hermes-live`** (dandacompany) \u2014 multi-provider live voice (Gemini/Grok/Qwen/
  Codex) in Desktop \u2014 **macOS only**, so out on Mario's Linux laptop.
- **Phone**: `hermes-line` (Twilio: calls businesses, works phone menus), `hermes-phone`
  (places calls with explicit approval), `hermes-call-me` (phones Mario, PIN-gated),
  `hermes-ghost-call` (live hints on Mario's own calls), `clawcall` (US +1 calls,
  flat $8.99/mo, no Twilio account).
- **`hermes-whatsapp-voice`**, **`hermes-local-voice`** (local whisper memos),
  **`openrouter-voice`** (STT/TTS through OpenRouter \u2014 fits Mario's existing key).

## Realtime model cost (per conversation minute, ~30 s talk / 30 s listen)

- **Gemini Live** (native audio): **~$0.023/min** \u2014 cheapest clean path.
- `gpt-realtime-mini`: ~$0.030/min.
- `gpt-realtime-2.1`: ~$0.096/min ($32/M audio in, $64/M audio out, $0.40/M cached).
- GPT-Live-1 (hosted): $0.05/min active + $0.02/min standby + backend model.

Billing is per **session minute**; an always-open session drains money, open-on-demand does not.

## Billing: subscription lane vs API lane (Mario's setup)

Before quoting a price for OpenAI voice (GPT-Live / Realtime), check WHICH lane is in
effect — the same plugin bills completely differently:

- **Subscription lane** — Hermes holds an `openai-codex` credential (access+refresh
token, i.e. a ChatGPT/Codex sign-in, visible in `~/.hermes/auth.json` →
`active_provider` / `credential_pool`). Hermes mints Realtime client secrets with
`credentialed_provider_request`, so voice runs on the **ChatGPT subscription**: NO
per-minute API charge, but it eats the subscription's usage quota and rides an
**undocumented endpoint** (outside OpenAI's published terms — can break silently).
- **API lane** — an `OPENAI_API_KEY` is present. The plugin prefers it, and voice is
then **pay-per-minute** on a separate prepaid API balance.

Check with: no `OPENAI_API_KEY` in `~/.hermes/.env` AND `openai-codex` in
`auth.json`'s `credential_pool` ⇒ subscription lane, no per-use billing. `hermes-talk`
settings live in `TALK_*` env vars (`TALK_PROVIDER=openai`, `TALK_VOICE_MODE=native`,
`TALK_VOICE=<voice>`, `TALK_DISCORD_AUTO_JOIN=on`); Discord voice needs the bot token
plus `DISCORD_ALLOWED_USERS` / `TALK_DISCORD_OPERATOR_USER_IDS` set to Mario's ID.

**Where Mario sees consumption** (he asks this every time): `hermes usage --provider
openai-codex` prints the subscription's meters (`Provider: openai-codex (Plus)` / a
session window / a weekly window, each with `% remaining` and a reset time); plain
`hermes usage` prints the OpenRouter key quota + credit balance + spend per day/week/
month; `/usage` in any chat prints the same block. Report BOTH — voice rides the
subscription, the text model rides OpenRouter — or he will think the voice bill is the
whole bill.

## Telephony (Twilio, Mexico)

- Local MX number **$6.25/mo**; receive a call **$0.01/min**; Media Streams **+$0.0044/min**.
- Outbound: to MX landline $0.016/min, to **MX mobile $0.0473/min**.
- MX local numbers need a **regulatory bundle** (address + ID) \u2014 days. A US number
  is instant and cheap to receive.
- LiveKit's own phone numbers are **US-only and inbound-only**; bring a Twilio/Telnyx
  trunk for Mexico or for outbound.

## Self-host realtime gateway

- npm **`hermes-live-voice`** (bielcarpi) \u2014 a self-hosted realtime gateway for
  Hermes with a **Dashboard UI** (open Dashboard \u2192 Chat \u2192 *Start voice*); adapters
  for local, Gemini Live and OpenAI Realtime. Gives laptop + mic without Discord.
- The community Discord bridge `hermes-voice-bridge` is a **partial dump** \u2014 its
  value is the 8 documented patches to that sidecar and the Discord turn-detection
  finding; it is not runnable as published.
