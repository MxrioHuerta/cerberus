---
name: local-av-device-probe
description: "Use when testing mics, cameras or speakers on this machine."
version: 1.0.0
author: Cerberus (Hermes Agent)
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [PipeWire, ALSA, V4L2, Audio, Camera, Bluetooth]
    related_skills: [wake-word-voice-loop, laptop-wifi-radio-off, computer-use]
---

# Local A/V device probe (PipeWire, ALSA, V4L2)

How to answer "does this mic / camera / speaker work, and is it routed where I
think" with real evidence instead of assumptions. Everything here runs headless —
no GUI, no `pactl` (this machine has PipeWire + `wpctl`, not pulseaudio-utils).

## When to Use

- Mario connects a peripheral (camera, mic, Bluetooth speaker) and asks to try it.
- "Can you control my local devices?" — enumerate first, then show what is real.
- Audio or capture behaves differently after a device was plugged, slept or
  reconnected.

## 1. Enumerate before touching anything

```bash
wpctl status                      # devices, sinks, sources, filters, live streams
arecord -l; arecord -L | head -20 # ALSA capture devices
lsusb                             # what is physically attached
for d in /dev/video*; do echo "$d $(cat /sys/class/video4linux/$(basename $d)/name)"; done
pw-dump | python3 -c '...'        # authoritative ids + default.audio.sink/.source
```

- **Never hardcode node or card ids.** They change on every reconnect and a stale
  one fails with `Object '<n>' not found`. Resolve by name each run: the card by
  `api.bluez5.address`, the sink by `node.name`.
- `wpctl status` marks the default with `*`; cross-check against the `pw-dump`
  metadata `default.audio.sink` / `default.audio.source`, which is what apps
  actually follow.
- A UVC camera exposes two nodes: `/dev/video0` captures, `/dev/video1` is the
  metadata node and fails with `Inappropriate ioctl for device`. Expected, not a
  fault — do not report the camera as broken because of it.

## 2. Camera

```bash
FF=$HOME/.hermes/tools/ffmpeg-9.0.1-linux-x64/bin/ffmpeg
timeout 40 $FF -hide_banner -loglevel error -f v4l2 -i /dev/video0 \
  -frames:v 25 -update 1 -y /tmp/frame.png     # -update 1: the file ends up holding the LAST frame
$FF -f v4l2 -list_formats all -i /dev/video0   # supported codecs and sizes
```

- **The first frames are black.** A one-shot capture looks exactly like a dead
  camera; always spend ~2-3 s of warmup and keep the last frame.
- Judge it numerically before claiming anything: dump gray rawvideo and measure.
  Mean `> 8` is real content; `~0` is a black frame.

```bash
timeout 30 $FF -hide_banner -loglevel error -f v4l2 -i /dev/video0 -t 3 \
  -vf scale=320:180 -pix_fmt gray -f rawvideo - \
  | python3 -c "import sys,numpy as np; a=np.frombuffer(sys.stdin.buffer.read(),np.uint8); print('mean', a.mean())"
```

- Frames arrive but stay near-black -> covered lens / privacy shutter or a dark
  room. Report that, not "the camera works", and ask for light before retesting.
- View the frame yourself (vision) only to confirm it is a real image; describe
  whether it works, not the private content of his room.

## 3. Microphone

```bash
timeout 4 pw-record --format s16 --rate 16000 --channels 1 - > /tmp/mic.raw
# then RMS per second with numpy: live mic + noise floor in one number
```

- To rank several mics for voice, do not compare raw RMS alone: **play one fixed
  clip and push each recording through the same recognizer** the task uses
  (e.g. the Vosk grammar). Same clip, same decoder, comparable verdict:

```python
for node in sources:            # from pw-dump, media.class == Audio/Source
    rec = start_pw_record(node, "cmp.raw"); time.sleep(0.8)
    play(CLIP); time.sleep(2.6); stop(rec)
    print(node, rms(raw), grammar_decode(raw))   # rms alone lies, decode is the verdict
```

- Measured here: C270 webcam mic rms 2321 and internal DMIC rms 1356 both decode
  the wake word; AOKEO USB mic (106) barely; Tronsmart headset mic (630) not at
  all. A mic can be loud and still useless for a given decoder.
- Calibrate against the room: a few hundred counts RMS in a quiet room is normal
  for the internal DMIC; speech must be clearly above it.
- Check the gain when detection degrades: `wpctl get-volume @DEFAULT_SOURCE@`.
  A source left around 50% is a common silent cause of "it no longer hears me".
- **A webcam is not an audio device.** `arecord -l` listing only the onboard card
  means the camera publishes no capture stream, whatever its spec sheet says.
- `pw-record --target <nodo-inexistente>` exits 0 and quietly records the default
  source — it never tells you the node was wrong.

## 4. Speaker / sink

```bash
pw-play --target <node.name> file.ogg      # force one specific sink
wpctl set-default <node id>                # rejects Audio/Sink/Internal nodes
pw-dump | ... default.audio.sink           # verify what actually changed
```

- **`text_to_speech` does not play on the machine.** It returns an audio file the
  chat platform delivers as a voice note, so the room stays silent. For sound in
  the room (alarms, spoken announcements) generate the audio with `edge-tts`
  (`~/.hermes/wake/venv/bin/edge-tts ... --write-media /tmp/x.mp3`) and play it
  with `pw-play` — an alarm job here was sending a Telegram voice note at 07:00
  instead of waking anyone.
- **`pw-play` exiting 0 proves nothing.** It plays into whatever is current; when
  the default silently reverted (device slept, radio blocked) the message comes
  out of the wrong speaker with no error. Verify by recording the sink's monitor
  while it plays and checking RMS > 0:
  `pw-record --target <sink node> --format s16 --rate 16000 --channels 1 x.raw`.
- `pw-play --format s16 ... -` cannot read stdin (libsndfile treats `-` as a
  filename); plain `pw-play -` sniffs the container and streams fine.
- Bluetooth pairing, A2DP profiles and reconnecting a speaker that slept live in
  skill `wake-word-voice-loop` (section "Bluetooth speakers" + its
  `scripts/bt-audio-connect.sh`).

### Who is making that noise? (name the audio source)

"¿Sigues haciendo ruidos random en la laptop?" / "what is playing?" — do not stop
at "not me". Record the sink's monitor, measure it, and name the client with
`pw-dump`. Guessing wastes the turn; the client is always knowable.

1. Record the monitor of the sink you care about for a few minutes. The monitor
   source is `<sink node.name>.monitor` (internal speaker here:
   `alsa_output.pci-0000_00_1f.3-platform-skl_hda_dsp_generic.HiFi__Speaker__sink.monitor`);
   resolve it from `pw-dump`, never hardcode.
   ```bash
   timeout 245 pw-record --target <monitor> --format s16 --rate 48000 --channels 2 mon.wav
   ```
2. Measure with numpy — it lives in `~/.hermes/wake/venv/bin/python` (the system
   python may not have it). RMS per 0.1 s block, threshold `max(200, median*8)`,
   group contiguous loud blocks into events (a gap > 0.3 s starts a new one);
   report count, duration and peak. A quiet room floor is a few hundred counts;
   real playback lands in the thousands.
3. Name the source: `pw-dump` → nodes whose `info.state == 'running'`. Drop the
   sink, the source and your own `pw-record`; whatever remains is producing the
   sound (this machine: Firefox had an active stream, so the "random noises" were
   a browser tab, not the agent). Cross-check the live streams in `wpctl status`
   (a client showing `> Speaker:playback [active]`).
4. Rule out your own machinery before blaming the system: the wake listener is
   silent while `~/.hermes/wake/muted` exists, and `grep -c 'wake detectado'
   ~/.hermes/wake/wake.log` shows whether it has fired at all. No `module-loopback`
   / mic→speaker link in `pw-dump` means the mic is not feeding the speaker (so it
   is not feedback either).

Pitfalls:
- **`pgrep -f "pw-play|aplay|..."` matches your own shell command line** (the
  pattern is *in* the argv you are running), so it always "finds" a player. Use
  `pw-dump` state, not pgrep, to find what is playing.
- **Do not grep the journal by command substring.** Hermes runs every terminal
  command through a `systemd-run` wrapper that writes its whole bash line to the
  user journal, so `journalctl --user | grep -iE 'play|sound|notify'` floods with
  wrapper noise and hides the real line. Filter by unit (`-u <unit>`) or read the
  app's own log file instead.

### Playing a file out loud on request (recordings, video takes)

"Dilo por la bocina para grabar el video" = generate the audio file first (an MP3
from ElevenLabs/edge-tts, not a `text_to_speech` voice note) and play it with
`pw-play <file>`; the argument is a normal path, no `--format`, and `timeout N`
around it is fine.

```bash
XDG_RUNTIME_DIR=/run/user/$(id -u) wpctl inspect @DEFAULT_AUDIO_SINK@ | grep -E 'node.description|node.name'
XDG_RUNTIME_DIR=/run/user/$(id -u) wpctl set-volume @DEFAULT_AUDIO_SINK@ 0.75
XDG_RUNTIME_DIR=/run/user/$(id -u) timeout 150 pw-play /abs/path.mp3; echo exit=$?
XDG_RUNTIME_DIR=/run/user/$(id -u) wpctl set-volume @DEFAULT_AUDIO_SINK@ 0.58
```

- **Name the sink before saying where it played.** The default sink here is the
  Bluetooth Tronsmart (`node.description = "Tronsmart Nimo"`), so "the speakers"
  means that box, not the laptop; `wpctl inspect @DEFAULT_AUDIO_SINK@` is the
  evidence, and the room hears it wherever the box is.
- **"El altavoz de la laptop" and "la bocina" are different sinks** — the internal
  one is the `<...> HD Audio Controller Speaker` node, and it becomes the default
  whenever the Bluetooth box is off, asleep or soft-blocked. Same `pw-play`, other
  room. Decide which one he means from the ask (a video take on the laptop is the
  internal one), confirm the default, and say out loud which one you used.
- Raise the volume for the take and **put it back afterwards** — he records audio
  with the phone on the same room, and a sink left at 1.00 is a complaint later.
  On the internal speaker anything near 1.00 is audible from the hallway; ~0.7 is
  enough for a take.
- `wpctl get-volume` prints `Volume: 0.58`, appending `[MUTED]` only when the node
  is muted — absence of that tag is the check, there is no separate mute line.
- If he wants the same clip again for a second take, regenerate or replay the
  identical file; say the duration (it paces his recording) instead of playing it
  blind.

## 5. Do not depend on optional peripherals

- Pin the node the task needs (`--target <node.name>`) and code a fallback to the
  default when it is absent. A webcam, a USB mic or a Bluetooth speaker that
  disappears must never break the service that was using it.
- Re-probe instead of caching: ids, profiles and defaults all change when a
  device reconnects, sleeps or is unplugged. Say what you measured and when.
- Report peripherals as what they are: an extra, not a dependency.
