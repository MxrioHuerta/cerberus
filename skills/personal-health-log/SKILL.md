---
name: personal-health-log
description: "Log Mario's weight/training reports to Postgres salud."
version: 0.1.0
author: Cerberus (Hermes Agent)
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [Health, Habits, Postgres, Tracking]
    related_skills: [personal-finance-ledger, weekly-review-planning]
---

# Personal Health Log (Mario)

Keep the health record for Mario: weight and training adherence, in PostgreSQL, driven by short
reports he sends to chat. Goal is habit-building + weight loss; the deliverable is a stored,
queryable history and blunt trend readings — not a food diary.

## When to Use

- Mario reports weight, a workout, or a missed day (or answers the daily check-in cron).
- A weekly/monthly progress question, or the Sunday report job needs the data.
- Setting or changing his goal weight.
- Mario pide comparar su peso/IMC contra la población ("¿cómo me veo contra los mexicanos de mi
  edad?"): la cifra de él sale de `salud`, la de referencia nacional (ENSANUT) de
  `references/benchmarks-mexico.md` en la skill `personal-finance-ledger`.

## Do Not

- **Never log food per meal or ask for nutrition detail.** Mario does want calories, but only as a
  WEEKLY DAILY-AVERAGE read off his app (`kcal`), never meal by meal — per-meal logging is what he
  abandons.
- Never compare kcal ingested against active calories alone: the energy balance needs resting
  calories too (`ingeridas - activas - reposo`). Active-only always looks like a fake surplus.
- **Don't duplicate Apple Watch metrics** (active calories, sleep, steps) by asking him to type
  them. If integrated later, read an Apple Health export instead.
- Don't add metrics beyond the two that exist. More columns = abandoned system.
- Don't lecture, motivate with exclamation marks, or nag: one reminder per day, maximum.

## Device & data path (set 15-nov-2026)

Mario's tracker is a **Huawei Watch GT7 (46 mm)** paired to an **iPhone 16 Pro Max** (stored in
`meta.dispositivo`). Huawei Health is documented to push only **weight and workouts** to Apple
Health — resting energy does not arrive — so take `reposo` from the Mifflin BMR in `meta`
(`edad`/`estatura_cm`/`sexo`) and ask him only for ingested + active. Tell him once to set
weight/height/age/sex inside Huawei Health: with an empty or reset profile its calorie numbers are
garbage (a 6 km run logged as 125 kcal).

## Stack

- Postgres in the existing Docker container `fin-pg` (volume `fin_pgdata`), role `fin_app`,
  database **`salud`** — separate from `fin`. Never touch `fin` from here.
- CLI: `~/.hermes/salud/salud.py`. Pure Python, no DB driver: it shells out to
  `docker exec fin-pg psql -U fin_app -d salud` (the same trick the finance backup uses), so it
  works from any interpreter without psycopg installed.
- Bootstrap (idempotent): `~/.hermes/salud/bin/bootstrap_salud.sh`.
- Design notes: `~/.hermes/salud/PLAN.md`.

## Commands

```bash
S=~/.hermes/salud/salud.py
python3 $S peso 92.4 [YYYY-MM-DD] [--nota "en ayunas"]   # upsert, un peso por día
python3 $S entreno "pierna" 55 [YYYY-MM-DD]              # varios por día OK
python3 $S entreno "ninguno" 0                           # día fallado: se registra igual
python3 $S nota "<texto literal de Mario>"               # siempre primero, crudo
python3 $S kcal 2150 480 1650 --dias 7                   # promedio diario: ingeridas, activas, reposo
python3 $S meta edad 35 | meta sexo hombre | meta estatura_cm 170
python3 $S objetivo 75                                   # peso meta
python3 $S reporte 7                                     # peso+IMC, entrenos, racha, balance, TMB/TDEE
```

Tables (schema `salud`): `peso(fecha UNIQUE, kg, nota)`, `entreno(fecha, tipo, minutos, nota)`,
`calorias(fecha, dias, ingeridas, activas, reposo, nota)`, `mensaje(ts, canal, texto_crudo)`,
`meta(clave, valor)`. Metas vivas: `peso_objetivo=75`, `estatura_cm=170` (+ `edad`, `sexo` una vez
que los dé, que habilitan la línea de TMB/TDEE en `reporte`).

Arithmetic that matters: 1 kg of fat ≈ 7700 kcal, so a 550 kcal/day deficit ≈ 0.5 kg/week and a
~0.5 %/week loss is the sustainable band. Sign convention in `reporte`: positive balance = surplus.
Full target-calorie math, activity factors and the calibration loop: `references/energy-balance.md`.

## Targets & calibration (always do this before naming a calorie number)

- Compute BMR with Mifflin-St Jeor from `meta` (peso, estatura_cm, edad, sexo) — never from the
  watch's estimate, and never from a guess at his age.
- Pick the activity factor from what he actually does (1.2 sedentary for a desk programmer with no
  gym yet; 1.375 at 1-3 sessions/week) and say which one you used, because it moves the target by
  hundreds of kcal.
- Express the goal as a rate, not a number: "0.5 kg/week = ~550 kcal/day deficit". Rates above
  ~0.75 kg/week get abandoned, so recommend the sustainable one even when he asks for fast.
- Then calibrate: the estimate is a hypothesis. After 2-3 weeks compare predicted vs actual weight
  change and correct the intake target by the error — that loop is what makes the watch's noisy
  calories irrelevant.

## Procedure when he reports

1. Save his raw message first: `nota "<literal>"` — the record must be auditable.
2. Log weight if given (`peso <kg>`; context goes in `--nota`).
3. Log the session (`entreno "<tipo>" <min>`); if he did NOT train, log `entreno "ninguno" 0`
   anyway — missed days are the data that matters for adherence. **An unanswered question is not
   a "no"**: when the check-in asked about training and he only answered the weight, log the
   weight and ask about the session in the same one-line confirmation — never write `ninguno` on
   his behalf, because a fabricated missed day corrupts the streak the log exists to measure.
4. Confirm in ONE line (`anotado: 92.4 kg, pierna 55 min`). Nothing else.

## Automation

- `salud-reporte-semanal` (job `99a748c32638`): Sundays 19:00; asks for the week's calories
  (daily average: ingested + active + resting), then reports trend, adherence, energy balance vs
  the deficit target, one data-backed observation and one small action for the week.
- **El check-in diario se eliminó el 20-nov-2026 a petición de Mario** (le resultaba insistente).
  No recrearlo sin que él lo pida; el peso/entreno se registra cuando él lo reporta por su cuenta.

**Una semana sin historial no es una semana en cero.** Antes de pedir datos, corre
`reporte 7` y `reporte 14`: si el registro empezó hace menos de siete días, dilo y pide solo lo
que ya puede existir (peso de hoy, el entreno de ayer). Pedirle «las calorías de la semana que
cerró» cuando la tabla está vacía produce una respuesta como «no tengo datos» y quema la
credibilidad del job. La primera semana real se reporta en el domingo siguiente, no antes.

## Pitfalls

- `docker exec fin-pg psql -U postgres -c "..."` connects to the **postgres** database; schema
  `salud` only exists inside the `salud` database. Always pass `-d salud`.
- A minutes argument of `0` is valid — never decide positional indexes by truthiness
  (`if minutos:`) or `entreno "ninguno" 0` misparses the `0` as a date.
- No psycopg in the system python; go through `docker exec psql`, not a driver.
- **Un comentario cualitativo se guarda como `nota`, nunca como número.** Si dice «esta semana
  fue de chocolate» o «me porté mal», eso es contexto para el reporte y va crudo a
  `mensaje`/`nota`; no se traduce a kcal ni a un peso estimado. Inventarle una cifra para
  llenar la tabla envenena la tendencia que el sistema existe para medir.
- Never drop or prune the `fin_pgdata` volume: it holds both `fin` and `salud`.

## Verification

- [ ] Raw message stored in `salud.mensaje` before any interpretation.
- [ ] Weight row present for the reported date (upsert, not duplicated).
- [ ] Missed days recorded as `tipo='ninguno'`.
- [ ] Reply is one line; no food/nutrition questions asked.
