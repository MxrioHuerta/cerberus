#!/usr/bin/env bash
# Estrategia DCA semanal oportunista — wrapper de cron.
# El script decide solo: lunes-jueves avisa únicamente si hay oferta y no hay compra;
# viernes manda reporte obligatorio o resumen. Silencio = stdout vacío.
exec /usr/bin/python3 /home/mxrio/inversiones/dca.py --check
