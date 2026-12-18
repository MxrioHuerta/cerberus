#!/usr/bin/env python3
"""Guardián anti burn-in OLED: apaga el panel cuando nadie lo usa.

Escribe `bl_power` (4 = panel apagado / FB_BLANK_POWERDOWN, 0 = encendido) según
el tiempo de inactividad real del seat (mutter IdleMonitor). Al primer input el
panel vuelve solo, así que no deja la pantalla a oscuras.

Ojo: el valor de "apagado" es 4, no 1. El driver (y GNOME al blankear) usan 4;
escribir 1 no prendía/apagaba nada y se revertía a 4 cada 2 s, dejando un bucle
de escrituras.

Corre como servicio systemd --user (ver panel-guard.service).
"""
import datetime
import os
import re
import subprocess
import time

BL = "/sys/class/backlight/intel_backlight"
POWER = f"{BL}/bl_power"

IDLE_THRESHOLD = float(os.environ.get("PANEL_GUARD_THRESHOLD", "120"))  # s sin input para apagar
POLL = 2.0
LOG = os.path.expanduser("~/.hermes/logs/panel-guard.log")


def log(msg):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a") as fh:
        fh.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")


def sysfs(path):
    try:
        with open(path) as fh:
            return fh.read().strip()
    except OSError:
        return None


def write(path, value):
    try:
        with open(path, "w") as fh:
            fh.write(str(value))
        return True
    except OSError as exc:
        log(f"no pude escribir {path}: {exc}")
        return False


def idletime():
    """Segundos desde el último input del seat, según el compositor."""
    try:
        out = subprocess.run(
            ["gdbus", "call", "--session",
             "--dest", "org.gnome.Mutter.IdleMonitor",
             "--object-path", "/org/gnome/Mutter/IdleMonitor/Core",
             "--method", "org.gnome.Mutter.IdleMonitor.GetIdletime"],
            capture_output=True, text=True, timeout=5).stdout
        match = re.search(r"uint64 (\d+)", out)
        return int(match.group(1)) / 1000.0 if match else None
    except Exception:
        return None


def main():
    log(f"panel-guard arriba (umbral {IDLE_THRESHOLD:.0f}s, bl_power={sysfs(POWER)})")
    while True:
        idle = idletime()
        if idle is None:
            time.sleep(POLL)
            continue
        want = "4" if idle >= IDLE_THRESHOLD else "0"
        current = sysfs(POWER)
        if current not in (None, want):
            if write(POWER, want):
                log(f"panel bl_power {current}->{want} (idle {idle:.0f}s)")
        time.sleep(POLL)


if __name__ == "__main__":
    main()
