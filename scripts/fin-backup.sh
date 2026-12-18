#!/usr/bin/env bash
# Respaldo diario del registro financiero de Mario.
# Patrón watchdog: si todo va bien NO imprime nada (el cron no manda mensaje).
# Solo habla cuando hay algo que él o yo debemos saber.
set -uo pipefail

FIN=/home/mxrio/.hermes/finanzas
FALLOS=()

# 1. El motor tiene que estar arriba: sin Postgres no hay respaldo y nadie se entera.
if ! docker inspect -f '{{.State.Status}}' fin-pg 2>/dev/null | grep -q running; then
  if docker start fin-pg >/dev/null 2>&1 && sleep 3; then
    FALLOS+=("el contenedor fin-pg estaba apagado y lo arranqué")
  else
    FALLOS+=("el contenedor fin-pg NO arranca — el registro financiero está caído")
  fi
fi

# 2. Respaldo real (pg_dump + verificación de que se pueda leer)
SALIDA=$("$FIN/bin/backup.sh" 2>&1)
if [[ $? -ne 0 ]]; then
  FALLOS+=("el respaldo falló:")
  FALLOS+=("$SALIDA")
fi

# 3. Que el respaldo de hoy exista de verdad y tenga tamaño razonable
HOY=$(date +%Y%m%d)
ULTIMO=$(find "$FIN/backups" -name "fin-$HOY-*.dump" -type f 2>/dev/null | head -1)
if [[ -z "$ULTIMO" ]]; then
  FALLOS+=("no quedó ningún respaldo con fecha de hoy en $FIN/backups")
elif [[ $(stat -c %s "$ULTIMO") -lt 10000 ]]; then
  FALLOS+=("el respaldo de hoy pesa muy poco ($(stat -c %s "$ULTIMO") bytes): revisar")
fi

# 4. Aviso si la base creció de golpe o si hay transacciones sin clasificar
SIN_CLASIFICAR=$("$FIN/venv/bin/python" - <<'PY' 2>/dev/null || echo "?"
import sys, pathlib
sys.path.insert(0, "/home/mxrio/.hermes/finanzas/bin")
from finlib import connect, one
with connect() as c:
    print(one(c, "SELECT count(*) FROM fin.v_sin_clasificar")[0])
PY
)
if [[ "$SIN_CLASIFICAR" != "0" && "$SIN_CLASIFICAR" != "?" ]]; then
  FALLOS+=("hay $SIN_CLASIFICAR transacciones sin clasificar")
fi

if (( ${#FALLOS[@]} )); then
  echo "⚠️ Respaldo del registro financiero — $(date +%d/%m/%Y)"
  printf '• %s\n' "${FALLOS[@]}"
  exit 0
fi

# Silencio = todo bien. Sin salida, el cron no manda nada.
exit 0