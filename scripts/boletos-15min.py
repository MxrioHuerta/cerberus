#!/usr/bin/env python3
"""Cerberus · boletos de camion: manda el PDF en la hora previa a la salida.

Lee los correos de boletos de Rapi2s / Autovias en Gmail, detecta la hora de
salida del boleto y, cuando faltan <=60 min, descarga el PDF adjunto a
~/.hermes/boletos/pdfs/ y lo imprime como MEDIA:<ruta> para que el cron lo
entregue como documento. Sin salidas en ventana: stdout vacio (no manda nada).

Pensado para correr como job no_agent cada 30 min (cero LLM).
"""
import base64
import html as htmlmod
import importlib.util
import json
import os
import re
import sys
from datetime import datetime, timedelta

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    from backports.zoneinfo import ZoneInfo  # type: ignore

HOME = os.path.expanduser("~")
BASE = os.path.join(HOME, ".hermes", "boletos")
STORE = os.path.join(BASE, "viajes.json")
SENT = os.path.join(BASE, "enviados.json")
PDFDIR = os.path.join(BASE, "pdfs")
GAPI = os.path.join(HOME, ".hermes", "skills", "productivity",
                    "google-workspace", "scripts", "google_api.py")
TZ = ZoneInfo("America/Mexico_City")

MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
         "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9,
         "octubre": 10, "noviembre": 11, "diciembre": 12}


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


def _flatten(h):
    h = re.sub(r"(?is)<style.*?</style>", " ", h)
    h = re.sub(r"(?is)<script.*?</script>", " ", h)
    h = re.sub(r"(?is)<br\s*/?>", "\n", h)
    h = re.sub(r"(?is)<[^>]+>", "\n", h)
    h = htmlmod.unescape(h)
    return re.sub(r"\n\s*\n+", "\n", h).strip()


def _parse_sale(text):
    m = re.search(
        r"Sale\s*\n\s*\w+,?\s*(\d{1,2})\s+de\s+(\w+)\s*-?\s*(\d{1,2}):(\d{2})\s*(AM|PM)",
        text, re.I)
    if not m:
        return None
    day, mes, hh, mm, ap = m.groups()
    mesn = MESES.get(mes.lower())
    if not mesn:
        return None
    hh = int(hh) % 12
    if ap.upper() == "PM":
        hh += 12
    now = datetime.now(TZ)
    for yr in (now.year, now.year + 1):
        try:
            dt = datetime(yr, mesn, int(day), hh, int(mm), tzinfo=TZ)
        except ValueError:
            continue
        if dt > now - timedelta(days=1):
            return dt
    return None


def _field(text, name):
    m = re.search(rf"{name}\s*\n\s*(.+)", text)
    return m.group(1).strip() if m else ""


def _pdf_part(payload):
    if payload.get("mimeType") == "application/pdf" and payload.get("body", {}).get("attachmentId"):
        return payload
    for p in payload.get("parts", []) or []:
        found = _pdf_part(p)
        if found:
            return found
    return None


def _service():
    spec = importlib.util.spec_from_file_location("gapi", GAPI)
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    return g.build_service("gmail", "v1")


def refresh_from_gmail():
    """Busca boletos recientes y devuelve [{id, dep, origen, destino, asiento, pdfname}]."""
    svc = _service()
    q = ("from:(rapi2s.com.mx OR autovias.com.mx) "
         "subject:(boletos) newer_than:60d")
    res = svc.users().messages().list(userId="me", q=q, maxResults=25).execute()
    trips = []
    for it in res.get("messages", []):
        mid = it["id"]
        m = svc.users().messages().get(userId="me", id=mid, format="full").execute()
        payload = m["payload"]
        text = ""
        for p in payload.get("parts", []) or []:
            if p.get("mimeType") == "text/html":
                text = _flatten(base64.urlsafe_b64decode(p["body"]["data"]).decode("utf-8", "ignore"))
                break
        dep = _parse_sale(text)
        pdf = _pdf_part(payload)
        if not (dep and pdf):
            continue
        edad = lambda dt: (dt - datetime.now(TZ))
        delta = edad(dep)
        # Solo viajes presentes o muy cercanos: descarta boletos viejos que el
        # parser de año pudo empujar a un año futuro.
        if delta < timedelta(days=-1) or delta > timedelta(days=45):
            continue
        trips.append({
            "id": mid,
            "dep": dep.isoformat(),
            "origen": _field(text, "Origen"),
            "origen_nodo": "",
            "destino": _field(text, "Destino"),
            "asiento": _field(text, "Asientos"),
            "pdfname": pdf.get("filename") or f"{mid}.pdf",
            "attachment_id": pdf["body"]["attachmentId"],
            "msg_id": mid,
        })
    return trips


def _store_fresh():
    """Actualiza la cache desde Gmail si tiene >12 h o esta vacia; usa cache si no."""
    cache = _load(STORE, None)
    now = datetime.now(TZ)
    if cache and cache.get("updated"):
        try:
            age = now - datetime.fromisoformat(cache["updated"])
            if age < timedelta(hours=12):
                return cache.get("viajes", [])
        except Exception:
            pass
    try:
        viajes = refresh_from_gmail()
    except Exception:
        # Sin red/credenciales: cae a la cache existente y no rompe el tick.
        return (cache or {}).get("viajes", [])
    _save(STORE, {"updated": now.isoformat(), "viajes": viajes})
    return viajes


def _download(svc, trip):
    os.makedirs(PDFDIR, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", trip["pdfname"])
    path = os.path.join(PDFDIR, f"{trip['id']}_{safe}")
    if not os.path.exists(path):
        att = svc.users().messages().attachments().get(
            userId="me", messageId=trip["msg_id"], id=trip["attachment_id"]).execute()
        with open(path, "wb") as fh:
            fh.write(base64.urlsafe_b64decode(att["data"]))
    return path


def _label(trip):
    d = datetime.fromisoformat(trip["dep"])
    dias = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
    return (f"Camion a {trip['destino']} — sale {dias[d.weekday()]} "
            f"{d.day} {d.strftime('%H:%M')}, asiento {trip['asiento']}")


def collect_due():
    """Lineas a enviar (caption + MEDIA) para boletos en ventana. [] si nada.

    Reutilizable por avisos.py: NO imprime, solo devuelve las lineas y marca enviados.
    """
    viajes = _store_fresh()
    if not viajes:
        return []
    sent = _load(SENT, {})
    now = datetime.now(TZ)
    due = []
    for t in viajes:
        try:
            dep = datetime.fromisoformat(t["dep"])
        except Exception:
            continue
        mins = (dep - now).total_seconds() / 60.0
        if t["id"] in sent:
            continue
        if 0 <= mins <= 60:
            due.append(t)
    if not due:
        return []
    try:
        svc = _service()
    except Exception:
        return []
    out = []
    for t in due:
        try:
            path = _download(svc, t)
        except Exception:
            continue
        sent[t["id"]] = now.isoformat()
        out.append(f"🎫 {_label(t)}. Lleva tu INE.")
        out.append(f"MEDIA:{path}")
    _save(SENT, sent)
    return out


def main():
    out = collect_due()
    if out:
        sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
