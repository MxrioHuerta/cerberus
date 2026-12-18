#!/usr/bin/env bash
# Connect a Bluetooth speaker and make it the default output — resolving the
# PipeWire card/node ids at run time, because they change on every reconnect.
#
#   bt-audio-connect.sh <MAC> [profile-index]
#     131074 a2dp-sink-sbc_xq (default, high quality)
#     131073 a2dp-sink (plain SBC, safest)
#
# Ends by playing a short beep into the speaker and recording its monitor, so
# "it connected" is never confused with "audio actually reaches it".
set -uo pipefail

MAC="${1:?uso: bt-audio-connect.sh <MAC> [profile-index]}"
PROFILE="${2:-131074}"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"

# The radio soft-blocks itself on this laptop; a blocked adapter disconnects the
# speaker and drops the pairing, so unblock before anything else.
rfkill unblock bluetooth 2>/dev/null
bluetoothctl power on >/dev/null 2>&1
bluetoothctl show 2>/dev/null | grep -qi 'Powered: yes' || {
  echo "FALLO: el adaptador no enciende (¿rfkill hard-block?)"; exit 1; }

bluetoothctl --timeout 15 scan on >/dev/null 2>&1
bluetoothctl pair  "$MAC" 2>&1 | tail -1
bluetoothctl trust "$MAC" >/dev/null 2>&1
bluetoothctl connect "$MAC" 2>&1 | tail -1
sleep 3
bluetoothctl info "$MAC" 2>/dev/null | grep -iE 'name|connected|battery'

python3 - "$MAC" "$PROFILE" <<'PY'
import json, os, subprocess, sys, time
mac, profile = sys.argv[1], sys.argv[2]
env = dict(os.environ)

def nodes():
    out = subprocess.run(["pw-dump"], capture_output=True, text=True, env=env).stdout
    return json.loads(out)

def find(d):
    card = sink = None
    for o in d:
        p = (o.get("info") or {}).get("props") or {}
        if o.get("type") == "PipeWire:Interface:Device" and p.get("api.bluez5.address") == mac:
            card = o["id"]
        if o.get("type") == "PipeWire:Interface:Node" and p.get("node.name", "").startswith("bluez_output."):
            sink = o["id"]
    return card, sink

card, sink = find(nodes())
if not card:
    print("FALLO: el dispositivo no aparece como card bluez5; ¿conectado?")
    sys.exit(2)
subprocess.run(["wpctl", "set-profile", str(card), profile], env=env)
time.sleep(3)
card, sink = find(nodes())
if not sink:
    print("FALLO: no hay nodo bluez_output tras cambiar el perfil")
    sys.exit(3)
subprocess.run(["wpctl", "set-default", str(sink)], env=env)
subprocess.run(["wpctl", "set-volume", str(sink), "0.70"], env=env)
print(f"card={card} sink-node={sink} perfil={profile}")
PY
sleep 2

# Self-check: default sink must be the Bluetooth node, and a beep must show up
# on that node's monitor. Without this, a silent fallback to the laptop speaker
# looks exactly like success.
python3 - "$MAC" <<'PY'
import array, json, math, os, struct, subprocess, sys, tempfile, time, wave
mac = sys.argv[1]
env = dict(os.environ)
d = json.loads(subprocess.run(["pw-dump"], capture_output=True, text=True, env=env).stdout)
default = ""
node = None
for o in d:
    if o.get("type") == "PipeWire:Interface:Metadata":
        for m in o.get("metadata") or []:
            if m.get("key") == "default.audio.sink":
                default = (m.get("value") or {}).get("name", "")
    p = (o.get("info") or {}).get("props") or {}
    if o.get("type") == "PipeWire:Interface:Node" and p.get("node.name", "").startswith("bluez_output."):
        node = p["node.name"]
print("default.audio.sink =", default)
if not node or default != node:
    print("FALLO: la salida por defecto no es la bocina")
    sys.exit(4)

tmp = tempfile.mkdtemp()
beep, raw = os.path.join(tmp, "beep.wav"), os.path.join(tmp, "mon.raw")
with wave.open(beep, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
    w.writeframes(b"".join(struct.pack("<h", int(9000 * math.sin(2 * math.pi * 880 * i / 16000)))
                           for i in range(6400)))
rec = subprocess.Popen(["pw-record", "--target", node, "--format", "s16",
                        "--rate", "16000", "--channels", "1", raw],
                       env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(0.8)
subprocess.run(["pw-play", beep], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
rec.terminate(); rec.wait()
a = array.array("h")
with open(raw, "rb") as fh:
    a.frombytes(fh.read())
peak = max((abs(v) for v in a), default=0)
print("monitor de la bocina: pico", peak)
print("OK: la bocina suena" if peak > 200 else "FALLO: la bocina no recibió audio")
sys.exit(0 if peak > 200 else 5)
PY
