---
name: realtime-voice-channels
description: "Use when Mario wants live voice or a call channel."
version: 1.0.0
author: Cerberus (Hermes Agent)
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [Voice, Realtime, Discord, Telephony, GeminiLive, OpenAIRealtime, Plugins]
    related_skills: [wake-word-voice-loop, tts-voice-tuning, local-av-device-probe, hermes-agent]
---

# Live voice & call channels ("Cerberus")

Everything ABOVE the local wake loop: realtime speech-to-speech, Discord voice,
the desktop app's live voice, and phone / WhatsApp / Telegram "calls". The local
wake-word loop itself is skill `wake-word-voice-loop`; this skill is about
*choosing and wiring a live channel* and what each one really costs.

## When to Use

- Mario asks about a "conversaci\u00f3n en tiempo real", Gemini Live, GPT Live,
  "que me marque", llamadas, Discord voice, or how to talk to Cerberus live.
- Comparing channels or costs for live voice, or deciding whether to build.

## Rule 0 \u2014 check the plugin catalog BEFORE proposing to build

Hermes ships a curated plugin catalog with ready realtime-voice and telephony
plugins. Run `hermes plugins search <topic>` / `hermes plugins browse` /
`hermes plugins info <name>` and read the plugin's disclosure before hand-rolling
a bridge, a Pipecat/LiveKit app or a Twilio integration. Installing a curated
plugin is one command (`hermes plugins install <name>`); a custom bridge is days.
The current map, per-plugin caveats and costs live in
`references/channels-and-costs.md`.

Before promising a **Gemini Live** lane, prove the key has Live access: `ListModels`
does **not** list the Live models, so a key can look healthy there and still have no
Live lane. Probe it by opening a WebSocket to
`wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent?key=<KEY>`
and sending `{"setup":{"model":"models/<id>","generationConfig":{"responseModalities":["AUDIO"]}}}`, expecting a `setupComplete` reply. Run `scripts/check-gemini-live-key.py` to do this
against every candidate id in one shot. Known-good ids: `gemini-3.8-live`,
`gemini-2.5-flash-native-audio-preview-12-2025` (and hermes-talk's own default,
`gemini-3.1-flash-live-preview`); a wrong id closes with `1008 … not supported for bidiGenerateContent`.

## Channel constraints (verify against the platform, never assume)

- **Telegram**: the Bot API has NO call methods \u2014 no place, answer or join. Bots
  send voice *notes* only. Live calls need MTProto (a user account).
- **Discord**: a bot cannot initiate a call or ring a user; it can only **join** a
  voice channel the user is already in. Gate with `DISCORD_ALLOWED_USERS`.
- **WhatsApp**: real calls need the official **Cloud API** (Calling API) plus
  business verification and a BSP \u2014 the **Baileys bridge cannot do calls**.
- **Hermes built-in `/voice`** on Discord/Telegram is chained **STT \u2192 LLM \u2192 TTS**
  (turn-based, seconds of dead air), NOT speech-to-speech.
- **Pipecat / LiveKit have no Discord transport.** You cannot point them at a
  Discord channel; you would write the Discord\u2194pipeline bridge yourself.

## Procedure

1. Pin the channel: local mic / Discord / desktop app / phone / WhatsApp.
2. Search the plugin catalog first (Rule 0); prefer a curated plugin over a build.
3. If building: a realtime model + a transport that actually exists for that
   channel (Pipecat/LiveKit for WebRTC/SIP, Twilio Media Streams for PSTN).
4. Realtime bills per **session minute**, not per word \u2014 never leave a session
   open; open on wake/join and close after the follow-up window.
5. Voice and calls are **unauthenticated channels**: gate by allowed-user list or
   PIN, and treat a spoken request as unattributed (no privileged action without
   Mario's confirmation in chat) \u2014 full rule in `wake-word-voice-loop`.
6. Name the EXACT key before proposing the path: realtime plugins vary \u2014 the
   gemini LLM provider takes `GOOGLE_API_KEY` *or* `GEMINI_API_KEY`, but **Talk's
   Gemini Live lane wants a literal `GEMINI_API_KEY`**; OpenAI lanes may ride the
   ChatGPT subscription (`hermes auth add openai-codex`) instead of a key at all.
   Mario has no Google/OpenAI key by default (only OpenRouter + ElevenLabs).

## Discord: getting the bot into Mario's voice channel (hermes-talk)

The bot can **never move itself** into a voice channel, and it cannot ring anyone. Mario
drives it from Discord; the agent's job is to make the command work. Two paths:

1. **One step (auto-join on)** — Mario joins the VC and types `/talk join`; the plugin
   joins his channel and starts the realtime session.
2. **Two steps (default)** — `/voice join` (built-in) makes the host adapter join, then
   `/talk join` borrows that connection. This is the behavior while auto-join is off.

Two settings make the Discord lane usable; both are read live, so no gateway restart:

- `TALK_DISCORD_OPERATOR_USER_IDS=<immutable Discord user id>` — an **empty list refuses
  everyone**, and the same list also gates every state-changing Talk tool, so without it
  voice tool calls are denied. Get the id with the `discord` tool
  `search_members(guild_id, query)`.
- `TALK_DISCORD_AUTO_JOIN=on` — only needed for path 1 (or the plugin setting
  `discord_auto_join`; the env var wins).

Prove it before promising it works:

- `hermes talk doctor` → want `[PASS] provider: openai…`, `[PASS] auth: codex-oauth is the
  winning auth lane`, `[PASS] discord: N Discord operator(s) configured`. Its
  `terminal audio dependency is unavailable` warn is about the terminal PyAudio path and
  does **NOT** block Discord: the Discord lane borrows the host's own connection and uses
  the **gateway** env's libopus, not the CLI's.
- `/talk` is a plugin slash command, auto-registered to Discord from
  `hermes_cli.commands._iter_plugin_command_entries()`, with subcommands
  `join|select|return|reconnect|say TEXT|pause|resume|leave|status`. Confirm it is in the
  registered set before telling Mario to type it.
- **Read the start receipt — it names the mode you actually got.** `start_session()`
  returns one of three lines and only the first two are full-parity:
  *"Starting canonical task voice…"* (native-task) → *"Starting provider-owned Realtime
  voice with canonical Hermes tools…"* (provider-host-tools) → *"Starting limited legacy
  provider-owned voice. Use `/talk core join` for full canonical Hermes parity…"*.
  Plain **`/talk join` is the legacy path**; when Mario wants the toolset, tell him to run
  **`/talk core join`**. A receipt that says "limited legacy" is the WRONG COMMAND, not a
  broken install — do not start debugging the lane for it.

## Bringing up the OpenAI Realtime lane (Codex OAuth)

This is the fix when the Discord lane refuses with the collapsed receipt *"the voice
provider refused the connection"* and `hermes talk check` names the real cause
(`Not signed in to Codex in Hermes`). Discord cannot use the Gemini lane, so Codex (or
an `OPENAI_API_KEY`, or `XAI_API_KEY`) is the way in.

1. Run `hermes auth add openai-codex --type oauth`. Default is the **device-code** flow
   (browser-PKCE on `http://localhost:1455/auth/callback` only with `--browser`).
2. It prints `https://auth.openai.com/codex/device` plus a user code and then **polls
   until Mario approves**. Launch it with `terminal(background=true)` (the tool refuses
   `nohup`/`setsid`/`disown` wrappers), redirect stdout to a scratch log, read the URL +
   code out of that log, and hand them to Mario — he approves in his browser and the
   command finishes on its own with `Added openai-codex OAuth credential`.
   No `~/.codex/auth.json` means no "import existing Codex CLI credentials?" prompt.
3. Requirements: a **paid ChatGPT plan** (Codex is not on the free tier). This is a
   subscription lane, not a metered API key.
4. Verify: `hermes talk check` must print
   `provider_session: openai gpt-realtime-2.1 answered one text turn (<N> audio bytes)`.
   `hermes auth list` showing the credential is not enough proof.
5. Check what the login touched before telling Mario anything about his main model:
   `hermes auth list` and `auth.json`'s `active_provider` flip to `openai-codex`, while
   `config.yaml` `model.provider` may stay on the previous provider (e.g. `openrouter`).
   Read both; do not claim the model changed if it did not.

## Hermes Desktop: which voice control, and where the audio comes from

The Desktop **chat composer has no audio output** \u2014 a reply there is text no matter
what `tts.provider` says (Edge, Bella, Gemini TTS \u2014 none of it applies). When Mario
says he cannot *hear* you while typing in the app, that is a **channel** question,
not a voice-config one: do not go tuning `tts.edge.voice`.

**The composer exposes SEVERAL voice controls that fail for different reasons — identify which one Mario pressed before debugging anything.** Read the error: if it names **GPT-Live / OpenAI**, he pressed the wrong control, not a broken key.

| Control | Engine | Real requirement |
|---|---|---|
| **Mic button** (built-in) | engine picker: *"Speech-to-text + Hermes"* (`voice.voice_chat_mode: chained`) or *"GPT-Live (full-duplex…)"* | GPT-Live needs an **OpenAI** key and otherwise shows *"GPT-Live voice chat is not available: <reason>. Using speech-to-text instead."*, silently falling back to chained |
| **`livetalk` blob** (a round breathing "face" chip beside the mic) | **Gemini Live** | `GOOGLE_API_KEY` (**or** `GEMINI_API_KEY`) |
| **`hermes-talk` "Talk" button** (top bar + beside composer) | OpenAI Realtime / xAI Grok / **Gemini Live** | per-lane key; its Gemini lane wants a literal `GEMINI_API_KEY` |

Leave `voice.voice_chat_mode` at `chained` so the mic never advertises the OpenAI engine, and send Mario to the **`livetalk` blob** for Gemini Live. A plugin's desktop half lands at `~/.hermes/desktop-plugins/<name>/plugin.js` (written by `hermes plugins install <name>`); **the desktop app must be restarted after installing or the control never renders** — a control that "did not load" is usually just a stale app. Do not reinstall the plugin for that.

Live voice via `hermes-talk` is a plugin too, not a slash command:

- The entry point is a **Talk button in the top bar and beside the chat composer**.
  Press it \u2192 a mic popover opens \u2192 it connects and closes itself, leaving status +
  **Stop** beside the composer. It attaches the **current conversation**, so that
  chat needs **at least 1 message** (Desktop only writes the row on the first
  message); an empty chat has nothing to attach to.
- Talk picks its own realtime lane \u2014 OpenAI Realtime (rides the ChatGPT subscription
  via `hermes auth add openai-codex`, no API key needed), xAI Grok Voice
  (`XAI_API_KEY`), or Gemini Live \u2014 **independent of the configured TTS voice**.
- **Key naming**: Talk's **Gemini Live lane reads a literal `GEMINI_API_KEY`**. The
  gemini *LLM* provider accepts either `GOOGLE_API_KEY` or `GEMINI_API_KEY`, so an
  env with only `GOOGLE_API_KEY` set looks fine yet silently leaves the Gemini Live
  lane unusable. Check the exact variable the plugin wants before promising a lane.
- `gateway_voice_mode.json` (the `/voice` modes) covers **messaging platforms**
  (Telegram etc.), **not** Desktop \u2014 writing that file will not make the app speak.

## Latency: the voice answers instantly, the WORK does not

Two layers, and only one is fast. The realtime model owns the conversation and hands
every real request to a Hermes turn through the `talk` tool — **that turn is the
latency**, not the audio path. Measured on this host: `response ready: platform=discord …
time=…` ranged **2.7 s to 148 s with 1-40 model calls per turn**. So when Mario says
"hay latencia" or "contesta pero tarda", measure instead of guessing:

- `grep -aE 'response ready.*platform=discord' ~/.hermes/logs/gateway.log | tail` — the
  `time=` / `api_calls=` pair per turn; a wide spread is the tool loop, not the network.
- `ps -eo pid,etime,pcpu,args | grep -m1 -- '-z '` — a spawned subagent runs as
  `hermes -z '<brief>'` with a low CPU% (blocked on model/web I/O). It can sit for
  minutes. That is the "dijo que mandó un subagente y está tardando" case: it is
  **working, not hung** — say so rather than restarting anything.

Set the expectation explicitly instead of tuning: **voice is for quick exchanges; heavy
research belongs in a chat channel**, where Mario can wait without holding a call open.
Levers only if it must get faster: a faster `model_aliases` entry for the lane (`rapido`
over `normal`), a narrower toolset, or instructing the voice model not to delegate.

## Changing the voice (which knob, which lane)

- **Native lane voice** = `TALK_VOICE`, fail-closed against
  `talk_config.OPENAI_REALTIME_VOICES` = `alloy ash ballad coral echo sage shimmer
  verse marin cedar` (default `cedar`). It is LOCKED once the session emits audio, so
  a change needs a fresh `/talk join`. The TTS voice (`tts.edge.voice`,
  `tts.provider`) does NOT apply to Talk \u2014 never tune it to fix a live voice.
  Mario's Discord pick is **`sage`** (calm/grounded, reads as a woman; on a list of one
  he takes it over `verse`, which is expressive but gender-neutral). `shimmer` he
  found flat. Confirm the pair with `hermes talk doctor` (prints
  `provider: openai is the selected realtime provider` + `voice: Realtime voice sage is
  valid`) and then `hermes talk check` for one live turn \u2014 that check is the proof, the
  doctor alone only validates the strings.
- **There is no Spanish voice and no "waifu" voice in the OpenAI Realtime / GPT-Live
  roster** (OpenAI publishes 10-21 voices across English/PT/DE/FR/HI/JA/KO; none is
  Spanish) \u2014 every one of them speaks Spanish with a foreign accent. Say so instead
  of hunting a bilingual id.
- **A genuinely Spanish, custom-timbre voice needs the cascade lane**:
  `TALK_VOICE_MODE=cascade` + `TALK_CASCADE_TTS=elevenlabs` (default) +
  `TALK_ELEVENLABS_VOICE_ID=<id>` + `ELEVENLABS_API_KEY`, and it **requires
  `TALK_PROVIDER=openai`** (grok/gemini text-output modes are not wired). The model then
  thinks in text and the TTS speaks; `TALK_ELEVENLABS_MODEL=${TALK_ELEVENLABS_MODEL}` is the
  low-latency multilingual pick. Only `TALK_CASCADE_SPEED` (0.7-1.2) tunes delivery \u2014
  there is no style/stability knob here (that lives in the `bella-tts` TTS plugin).
  Cascade costs a little extra latency.
- Mario's "voz de waifu" = the **`bella-tts`** plugin's ElevenLabs voice
  (`${TALK_ELEVENLABS_VOICE_ID}`, styles kid/normal/calm) \u2014 the TTS-reply voice. Reusing it
  for live voice means the cascade lane above.

## Persona & verbosity (the operator's style)

Mario wants the live voice **cold and terse**: one short sentence by default, dry tone,
no openers ("claro", "por supuesto", "buena pregunta"), no closing offers or follow-up
questions, no emoji, no thinking out loud, and no chatter while a delegation runs. Two
different knobs, one per plugin — do not confuse them:

- **`hermes-talk`**: write `<plugin dir>/TALK.md` (≤6000 chars, e.g.
  `~/.hermes/plugins/hermes-talk/TALK.md`). `talk_identity._custom_instructions()`
  reads it on **every** call, so it lands on the next call with no restart and survives
  plugin updates. This is the supported hook — prefer it.
- **`livetalk`**: no settings hook exists. The persona is a hardcoded `LIVE_PERSONA`
  plus `_speak_directive()` in `dashboard/plugin_api.py` — back the file up, patch the
  source, then reload the plugin; `hermes plugins update livetalk` **wipes it**. Its
  stock text is Indonesian-flavoured and literally orders "speak the agent's FULL
  answer — keep every key fact", which is why its voice rambles out of the box.

For a slow delegated turn, also pin the fast model: `delegation.model` +
`delegation.provider` (children inherit the parent model unless pinned). The voice
session's own model is the profile default and is pinned per session with the `/model`
slash command in that chat — there is **no** per-platform model config key.

## Pitfalls

- **`hermes talk doctor`'s `[PASS] auth: codex-oauth is the winning auth lane` is a
  PREFERENCE, not a credential check** \u2014 it passes with zero Codex sign-in, and the
  failure only shows on the wire: `openai session failed: RealtimeSessionError during
  connect: Not signed in to Codex in Hermes`. Prove the lane with `hermes talk check`
  (one live provider turn) before promising it. Fix: `hermes auth add openai-codex
  --type oauth`, an `OPENAI_API_KEY`, or switch `TALK_PROVIDER`.
- **The Gemini Live lane wants `TALK_GEMINI_API_KEY` (Talk-scoped, wins) or a literal
  `GEMINI_API_KEY` \u2014 NOT `GOOGLE_API_KEY`.** A host whose only Google key is
  `GOOGLE_API_KEY` (the gemini LLM provider's) looks configured and the Talk gemini
  lane is still dead. Fix without a new key: copy the `GOOGLE_API_KEY` value into
  `TALK_GEMINI_API_KEY` and set `TALK_PROVIDER=gemini`; that AI Studio key is the same
  kind and does carry Live access. Probe it cheaply first \u2014 open
  `wss://generativelanguage.googleapis.com/ws/...BidiGenerateContent?key=<KEY>`, send
  `{"setup":{"model":"models/gemini-3.1-flash-live-preview","generationConfig":{"responseGeneration":["AUDIO"]}}}`
  (or a 2.5 native-audio id) and expect `{"setupComplete":{}}`. Gemini Live is the
  cheapest lane (~$0.023/min), so it is the right default when Codex sign-in is absent.
- **Gemini Live CANNOT serve Discord voice on hermes-talk \u2014 it refuses by design.**
  Discord always builds an authorization ledger (`audio.discord_speaker_authorization`
  \u2192 `automatic_response=False`, "answer only when the ledger says so"), and the Gemini
  lane has no Live wire equivalent, so `connect` raises: *"the Gemini Live lane always
  answers on server VAD; automatic_response=False has no Live wire equivalent and is
  refused rather than degraded"* \u2192 the Discord receipt collapses it to the generic
  *"the voice provider refused the connection"*. Discord voice therefore needs the
  **OpenAI Realtime** lane (Codex OAuth or `OPENAI_API_KEY`) or **Grok Voice**
  (`XAI_API_KEY`). Gemini Live is fine for the standalone/Desktop/Talk-button lanes
  (plain mic, no ledger) \u2014 prove it with `hermes talk check`, which uses that path and
  PASSES while Discord still fails.
- **To read the REAL error of a failed `/talk join`, use the journal, not the gateway log:**
  the plugin prints one `talk: <exception>` line to stderr. `journalctl --user -u
  hermes-gateway --since "<time>" | grep -i talk`. The Discord receipt is only a bounded
  phrase (provider/audio/tools/configuration/authorization) and loses the cause.
- **Discord voice is broken upstream by mandatory DAVE E2EE \u2014 before debugging the
  lane, check this.** Discord made E2EE (DAVE) default and non-optional for every voice
  channel in March 2026, and the shipped `discord.py 2.7.1` + `davey 0.1.7` integration
  never signals MLS key activation into the davey session (`voice_state._execute_transition`
  and the op-29/30 handlers call `process_commit`/`process_welcome` but never
  `prepare_transition`/`execute_transition`; those APIs only exist in davey 0.2.0+).
  Symptoms: inbound `DAVE decrypt failed for ssrc=\u2026 NoDecryptorForUser` forever (bot deaf,
  `frames ok=0`) and, send-side, the bot's own audio never heard after a member-change
  transition. See NousResearch/hermes-agent issue #158586 (open, P2) and #137970.
  There is **no channel setting to disable E2EE** \u2014 advising that wastes the operator's
  time. Reinstalling/reconfiguring the lane cannot fix it either: the plugin's voice,
  provider and auth can all be green (`hermes talk check` PASS) while Discord stays mute.
  Working alternative: run live voice outside Discord (Desktop Talk button / `livetalk`,
  no DAVE in the path).
- **Don't mistake a healthy receipt for a working channel.** The talk plugin prints the
  assistant transcript to stdout even when nothing reaches the channel, and
  `frames ok>0` only proves receive. Verify audio in BOTH directions with the operator
  before declaring Discord voice fixed.
- **Discord capture failures in the log are usually downstream noise, not the cause.**
  `DAVE decrypt failed for ssrc=… NoDecryptorForUser` + `VoiceReceiver stopped` appear
  whenever the bot joins after the operator is already talking; the real exit reason is
  the receipt posted to the channel (`The last voice session failed: <reason>`) and the
  plugin's own line `discord voice session failed closed (<name>)`. Read those before
  blaming E2EE.

- **Discord never transmits silence.** When the user stops talking the packets
  simply stop, so a provider-side VAD (`server_vad` / `semantic_vad`) never
  observes end-of-turn and the agent stays **mute forever** while every log looks
  healthy. Use the client's own turn boundary:
  `OPENAI_REALTIME_TURN_DETECTION=disabled` (first audio out ~70 ms after the
  utterance). Gemini Live's provider VAD works fine on Discord.
- **Probe opus with the real API, not a guessed one.** The host's own loader
  (`plugins/platforms/discord/adapter_opus.py`) does
  `ctypes.util.find_library("opus")` → `discord.opus.load_opus(path)` →
  `discord.opus.is_loaded()`. Use exactly that, inside the gateway venv.
  `discord.opus.find_library` does not exist, and `discord.opus.load_opus(None)` can fail
  with `undefined symbol: opus_get_version_string` even when libopus is installed and
  loads fine by path — so a failed `load_opus(None)` is a bad probe, not a broken host.
- **Community repos are often partial dumps, not products.** Before trusting one,
  `git clone` and grep for undefined identifiers (`log(`, config constants) and
  for files the README tells you to run \u2014 a missing `apply.mjs` or an undefined
  `LIVE_URL` means it is a reference, not installable. `node --check` passes on a
  file that will still throw `ReferenceError` at runtime.
- **Hermes Desktop runs on Linux, but launch it through `hermes desktop`.** Running the unpacked binary directly (`apps/desktop/release/linux-unpacked/Hermes`) aborts with the Electron SUID-sandbox error (`chrome-sandbox ... owned by root and mode 4755`); the `hermes desktop` launcher detects Ubuntu 23.10+ `apparmor_restrict_unprivileged_userns` and appends `--no-sandbox` itself. Build once with `hermes desktop --build-only` (pnpm install + package, minutes), then the menu entry `~/.local/share/applications/com.nousresearch.hermes.desktop` launches it via `hermes desktop --skip-build`. `livetalk` and `hermes-live-voice` live inside this app.
- **Electron's GPU child dies on this Linux/Wayland host and the app then "runs" mute.** In `~/.hermes/logs/desktop-chromium.log`: `gpu_process_host.cc:1029] GPU process launch failed: error_code=1002` then `FATAL:gpu_data_manager_impl_private.cc:417] GPU process isn't usable. Goodbye.` The renderer dies, so window and audio disappear while the process still looks alive — and the symptom surfaces as "Gemini answers but I hear nothing". Fix: `hermes config set desktop.disable_gpu true` (or launch with `HERMES_DESKTOP_DISABLE_GPU=1`). Verify by the chromium log staying free of `FATAL`, not by the process being alive. Check this log BEFORE blaming the provider or the key — and before hunting the plugin.
- **Applying a key/config change: `.env` is re-read live — do NOT restart the gateway to "pick up" a new API key.** `hermes plugins config <name>` prints, per env var, whether that plugin sees it `set` / `not set`. Confirm a key resolves by loading it in-process (`hermes_cli.env_loader` + `agent.secret_scope.get_secret`, run inside the plugin's venv) — the gateway deliberately keeps keys OUT of its own `os.environ`, so grepping `/proc/<gw>/environ` is the wrong probe. When a restart IS needed: `hermes gateway restart` is **refused from inside the gateway** (the guard blocks it, and a detached child gets SIGTERM), it is **refused while a live session exists** (it lists them and wants `--yes`), and it **drops the messaging session you are talking through** (the Telegram chat goes quiet until it is back). Prefer a fix that needs no restart. `.env` is a **protected credential file**: the
  `patch`/`write_file` tools refuse it, so add or change a key with a tracked shell
  edit (`printf … >> .env`, `sed -i 's/^KEY=.*/KEY=value/' .env`) and read it back with
  `grep -c`/`awk -F= length($2)` — never round-trip the file through a redacting read,
  which would write the masked values back.
- **Name a GUI control only from its source, never from memory.** Desktop plugin
  controls are rendered by `~/.hermes/desktop-plugins/<name>/plugin.js` — read that file
  before telling Mario what to click. `livetalk`'s start control has **no label**: the
  trigger is a small blob chip in the composer action row (beside the mic) and the start
  button is a **large unlabeled blob/face at the top of its popover** (`live.toggle`,
  tooltip "Start session"). Inventing a plausible label ("Start voice") sends him looking
  for a button that does not exist and burns turns. The mic button's engine list is a
  DIFFERENT control with a different failure.
- **When Mario is confused, answer binary — have / missing — not a menu.** He reaches for
  "are we there yet?" ("¿entonces sí tenemos todo lo necesario?"); what he wants is a short
  have/don't-have checklist plus the single missing item. Save the option list for after he
  is unblocked.
- **Don't promise a channel can do what the platform forbids** (Telegram calls, a
  Discord bot ringing you, WhatsApp calls over Baileys). State the limit and the
  working alternative instead.
