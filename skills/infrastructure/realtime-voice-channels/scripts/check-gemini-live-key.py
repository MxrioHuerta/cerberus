#!/usr/bin/env python3
"""Prove a Google key has a Gemini **Live** lane before promising one.

`ListModels` does NOT list the Live models, so a key can look perfectly healthy
there and still have no Live lane. This opens the BidiGenerateContent socket and
reports which model ids actually answer `setupComplete`.

Usage:  python3 scripts/check-gemini-live-key.py [KEY]

The key comes from argv, else TALK_GEMINI_API_KEY / GEMINI_API_KEY /
GOOGLE_API_KEY in the process environment (export it, or source your env file
before running). Needs the `websockets` package (present in the Hermes venvs).
"""
import asyncio
import json
import os
import sys

CANDIDATES = [
    "gemini-3.8-live",
    "gemini-3.1-flash-live-preview",
    "gemini-2.5-flash-native-audio-preview-12-2025",
    "gemini-2.5-flash-native-audio-latest",
]


def resolve_key(argv):
    if len(argv) > 1 and argv[1].strip():
        return argv[1].strip()
    for name in ("TALK_GEMINI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY"):
        val = (os.environ.get(name) or "").strip().strip('"').strip("'")
        if val:
            print(f"key source: {name} (len {len(val)})")
            return val
    sys.exit(
        "no key found - pass one as argv[1], or export "
        "TALK_GEMINI_API_KEY / GEMINI_API_KEY / GOOGLE_API_KEY"
    )


async def probe(url, model, voice):
    try:
        import websockets
    except ImportError:
        sys.exit("websockets not importable - run inside a Hermes runtime venv")
    setup = {
        "model": f"models/{model}",
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
        },
    }
    try:
        async with websockets.connect(url, open_timeout=20, close_timeout=5) as ws:
            await ws.send(json.dumps({"setup": setup}))
            msg = await asyncio.wait_for(ws.recv(), timeout=20)
            data = json.loads(msg if isinstance(msg, str) else msg.decode())
            if "setupComplete" in data:
                return "OK setupComplete"
            return "unexpected: " + json.dumps(data)[:160]
    except Exception as exc:  # a 1008 means the id is not supported for bidiGenerateContent
        return f"{type(exc).__name__}: {str(exc)[:150]}"


async def main():
    key = resolve_key(sys.argv)
    url = (
        "wss://generativelanguage.googleapis.com/ws/"
        "google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
        f"?key={key}"
    )
    ok = False
    for model in CANDIDATES:
        verdict = await probe(url, model, "Kore")
        if verdict.startswith("OK"):
            ok = True
        print(f"{model:52} -> {verdict}")
    sys.exit(0 if ok else 1)


asyncio.run(main())
