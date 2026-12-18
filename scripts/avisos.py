#!/usr/bin/env python3
"""Cerberus · avisos: anuncia CUALQUIER evento y los boletos de camion antes de su hora.

Unifica dos fuentes en un solo tick (cero LLM):
  1) Eventos manuales (fiesta, cita, concierto, lo que sea) en
     ~/.hermes/eventos/eventos.json, con
     {id, titulo, dep, lugar, lat, lon, maps_url, imagen, lead, notas}.
     Se anuncian entre `lead` y `lead`+tick minutos antes; `lead` por defecto 120.
  2) Boletos de camion (delegado a boletos-15min.py, que lee Gmail) en su
     ventana 0-60 min antes de la salida.

Cada tick imprime caption + `MEDIA:<ruta>` de lo que ya cae en su ventana; stdout
vacio si nada. Pensado para job no_agent cada 30 min.

CLI:
  avisos.py add --titulo "..." --fecha "2026-12-10T19:00" --lugar "..." \\
               [--imagen /ruta.jpg] [--lead 120] [--notas "..."] [--lat L --lon G]
  avisos.py list
  avisos.py remove --id ID
  avisos.py run            # default: lo que corre el cron
"""
import argparse
import importlib.util
import json
import os
import subprocess
import sys
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

HOME = os.path.expanduser("~")
BASE = os.path.join(HOME, ".hermes", "eventos")
STORE = os.path.join(BASE, "eventos.json")
SENT = os.path.join(BASE, "enviados.json")
BOLETOS = os.path.join(HOME, ".hermes", "scripts", "boletos-15min.py")
MAPS = os.path.join(HOME, ".hermes", "skills", "productivity", "maps",
                    "scripts", "maps_client.py")
TZ = ZoneInfo("America/Mexico_City")
DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
MESES = ["", "ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep",
         "oct", "nov", "dic"]
DEFAULT_LEAD = 120


def _load(path, default):
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception:
        return default


def _save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _parse_dt(s):
    dt = datetime.fromisoformat(str(s).strip())
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TZ)
    return dt


def _fmt(dt):
    return f"{DIAS[dt.weekday()]} {dt.day} {MESES[dt.month]} {dt.strftime('%H:%M')}"


def _geocode(lugar):
    """(lat, lon, maps_url, display) o None. Via maps_client.py como subproceso."""
    try:
        out = subprocess.run([sys.executable, MAPS, "search", lugar],
                             capture_output=True, text=True, timeout=45).stdout
        r = json.loads(out)["results"][0]
        lat, lon = float(r["lat"]), float(r["lon"])
        url = f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"
        return lat, lon, url, r.get("display_name", "")
    except Exception:
        return None


def cmd_add(args):
    events = _load(STORE, [])
    dep = _parse_dt(args.fecha)
    lat, lon, maps_url = args.lat, args.lon, args.maps
    if (lat is None or lon is None) and args.lugar:
        geo = _geocode(args.lugar)
        if geo:
            lat, lon, autourl, _ = geo
            maps_url = maps_url or autourl
    if not maps_url and lat is not None and lon is not None:
        maps_url = f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"
    img = os.path.abspath(os.path.expanduser(args.imagen)) if args.imagen else ""
    if img and not os.path.exists(img):
        print(f"AVISO: la imagen no existe: {img}", file=sys.stderr)
    ev = {
        "id": uuid.uuid4().hex[:12],
        "titulo": args.titulo,
        "dep": dep.isoformat(),
        "lugar": args.lugar or "",
        "lat": lat, "lon": lon,
        "maps_url": maps_url or "",
        "imagen": img,
        "lead": int(args.lead),
        "notas": args.notas or "",
    }
    events.append(ev)
    _save(STORE, events)
    print(f"Evento {ev['id']}: {ev['titulo']} — {_fmt(dep)} "
          f"(avisa {ev['lead']} min antes; maps={'si' if maps_url else 'no'}, "
          f"img={'si' if img else 'no'})")
    return ev


def cmd_list(args):
    events = _load(STORE, [])
    sent = _load(SENT, {})
    if not events:
        print("Sin eventos.")
        return
    for e in sorted(events, key=lambda x: x.get("dep", "")):
        tag = " [enviado]" if e["id"] in sent else ""
        print(f"{e['id']}  {_fmt(_parse_dt(e['dep']))}  {e['titulo']}{tag}  "
              f"lead={e.get('lead')}min  img={'si' if e.get('imagen') else 'no'}")


def cmd_remove(args):
    events = _load(STORE, [])
    new = [e for e in events if e["id"] != args.id]
    _save(STORE, new)
    print(f"Quitados {len(events) - len(new)}.")


def _event_blocks(now):
    events = _load(STORE, [])
    sent = _load(SENT, {})
    blocks, keep = [], []
    for e in events:
        try:
            dep = _parse_dt(e["dep"])
        except Exception:
            continue
        if dep < now - timedelta(days=1):
            continue  # poda: evento viejo
        keep.append(e)
        if e["id"] in sent:
            continue
        lead = int(e.get("lead", DEFAULT_LEAD))
        mins = (dep - now).total_seconds() / 60.0
        if not (0 <= mins <= lead):
            continue
        lines = [f"📌 {e['titulo']} — {_fmt(dep)}"]
        if e.get("lugar"):
            lines.append(f"📍 {e['lugar']}")
        if e.get("maps_url"):
            lines.append(f"🗺️ {e['maps_url']}")
        if e.get("notas"):
            lines.append(e["notas"])
        img = e.get("imagen")
        if img and os.path.exists(img):
            lines.append(f"MEDIA:{img}")
        sent[e["id"]] = now.isoformat()
        blocks.append("\n".join(lines))
    if len(keep) != len(events):
        _save(STORE, keep)
    _save(SENT, sent)
    return blocks


def _boletos_blocks():
    try:
        spec = importlib.util.spec_from_file_location("boletos15", BOLETOS)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.collect_due()
    except Exception:
        return []


def cmd_run(args):
    now = datetime.now(TZ)
    blocks = _event_blocks(now) + _boletos_blocks()
    if blocks:
        sys.stdout.write("\n\n".join(blocks) + "\n")


def main():
    p = argparse.ArgumentParser(description="Avisador de eventos y boletos de Cerberus")
    sub = p.add_subparsers(dest="cmd")
    a = sub.add_parser("add")
    a.add_argument("--titulo", required=True)
    a.add_argument("--fecha", required=True, help="ISO, ej 2026-12-10T19:00")
    a.add_argument("--lugar", default="")
    a.add_argument("--imagen", default="")
    a.add_argument("--lead", type=int, default=DEFAULT_LEAD, help="min antes (def 120)")
    a.add_argument("--notas", default="")
    a.add_argument("--lat", type=float, default=None)
    a.add_argument("--lon", type=float, default=None)
    a.add_argument("--maps", default="")
    sub.add_parser("list")
    r = sub.add_parser("remove")
    r.add_argument("--id", required=True)
    sub.add_parser("run")
    args = p.parse_args()

    if args.cmd == "add":
        cmd_add(args)
    elif args.cmd == "list":
        cmd_list(args)
    elif args.cmd == "remove":
        cmd_remove(args)
    else:
        cmd_run(args)


if __name__ == "__main__":
    main()
