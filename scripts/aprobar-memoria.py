#!/usr/bin/env python
"""Aplica las escrituras de memoria que quedaron en cola (equivalente a /memory approve).

Mario pidió expresamente el 14-nov-2026 aprobar todo lo que hubiera en la memoria. Se usa el
mismo camino que el comando interactivo: `apply_memory_pending` (replay contra el store,
saltando el gate). Antes de aplicar, el registro se verifica contra el `matched_entry` que se
congeló al momento de encolarlo, así que un cambio posterior de la memoria no se pisa.
"""
import json
import pathlib
import sys

HERMES = pathlib.Path("/home/mxrio/.hermes")
AGENT = HERMES / "hermes-agent"
sys.path.insert(0, str(AGENT))

from tools.memory_tool import MemoryStore, apply_memory_pending  # noqa: E402
from tools.write_approval import discard_pending                 # noqa: E402

pendientes = sorted((HERMES / "pending" / "memory").glob("*.json"))
if not pendientes:
    print("no hay nada pendiente")
    raise SystemExit(0)

store = MemoryStore()
for ruta in pendientes:
    rec = json.loads(ruta.read_text())
    pid = rec.get("id", ruta.stem)
    print(f"\n=== {pid} · target={rec['payload'].get('target')} ===")
    print(f"resumen: {rec.get('summary', '')[:160]}")
    res = apply_memory_pending(rec["payload"], store)
    if res.get("success"):
        print(f"APLICADO · {json.dumps({k: v for k, v in res.items() if k != 'entries'}, ensure_ascii=False)[:300]}")
        discard_pending("memory", pid)
        print("registro pendiente descartado")
    else:
        print(f"NO APLICADO: {res.get('error')}")
