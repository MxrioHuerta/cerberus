---
name: dca-semanal-inversiones
description: "Use when Mario reporta compras o aportes de su DCA semanal."
version: 1.0.0
author: Cerberus
license: MIT
metadata:
  hermes:
    tags: [inversiones, dca, finanzas-personales]
    related_skills: [personal-finance-ledger]
---

# DCA semanal oportunista (S&P 500 + NAFTRAC)

## When to Use

Cuando Mario confirme una compra o un aporte de la estrategia DCA semanal, o pregunte por
el estado/rendimiento de esa cuenta. No usar para el registro de gastos diarios ni para el
ahorro de la casa.

También cuando pregunte por inversiones fuera del DCA —«¿qué compro?», «¿es buen día?»,
«¿cuál es el mejor ETF?», «bajó X, ¿se recuperará?»—: el marco está en «Cuando pide opinión
de inversión», más abajo. Es la misma conversación recurrente y sin ese marco se contesta de
más o se contesta mal.

Estrategia de acumulación a 5+ años en `~/inversiones/`, separada del ahorro de la casa.
Nunca dar señales de venta ni de salida por cruces técnicos: solo acumulación.

## Archivos

- `~/inversiones/analiza.py` — motor de indicadores + `evaluar_oferta(ticker)`.
- `~/inversiones/dca.py` — decisión semanal, orden, bitácora y marcador.
- `~/inversiones/dca_config.json` — presupuesto, tickers y umbrales.
- `~/inversiones/bitacora.csv` — columnas: `fecha,semana_iso,tipo,ticker,titulos,precio,monto_mxn,nota`.
- `~/.hermes/scripts/dca_semanal.sh` — wrapper de cron (`--check`).

## Tickers (Yahoo ≠ clave GBM)

- S&P 500: Yahoo `SPYM.MX`; GBM/SIC `SPYM`. State Street SPDR Portfolio S&P 500, 0.02%.
- NAFTRAC: Yahoo `NAFTRACISHRS.MX`; GBM `NAFTRAC`. **`NAFTRAC.MX` en Yahoo está roto** (precio 45, exchange YHD): no usarlo.
- **Mario compra el producto USA, no la serie mexicana.** En GBM el comprobante dice producto `USA`, emisora `SPYM`, y se ejecuta en **dólares** (~USD 85/título, comisión 0.25%). Es el mismo ETF que `SPYM.MX`, pero en pesos vale ~19× (el precio MXN ya trae el tipo de cambio dentro). Preguntar cuál de las dos series compró —o leer el comprobante— antes de asumir; con el USA la config presupuestada en MXN no coincide con lo que ejecuta de verdad, y decírselo es parte del trabajo. El reporte y la orden que imprime `dca.py` cotizan la **serie MXN** (precio en pesos, ~19× el del USA): si él compra el producto USA, reescribir la orden en dólares —1 × SPYM a USD— antes de dársela.
- Tipo de cambio: `USDMXN=X`. Para valuar una compra en USD se usa el cierre del **día de la compra**, no el de hoy.

## Ejecutar la orden es suyo; registrarla es mío

`dca.py` **no está conectado al broker** (solo lee precios y lleva bitácora): no se puede
ejecutar la compra, y no se le piden ni se usan credenciales de GBM. Si pide "ejecuta la
compra hoy", la respuesta es la orden exacta para que la ponga él en la app y, cuando llegue
el comprobante, el asiento. Decirlo en la primera línea, no después de dos turnos.

## Cuándo el usuario confirma una compra

Registrar en la bitácora con la clave GBM (`SPYM`, `NAFTRAC`), no con el ticker de Yahoo:

```bash
python3 ~/inversiones/dca.py --registrar --compra NAFTRAC:5:69.51
python3 ~/inversiones/dca.py --registrar --fecha 2026-11-23 --tc 19.0764 \
  --compra SPYM:0.98979352:85.24:USD     # producto USA
```

Formato `TICKER:TITULOS:PRECIO[:CUR]`; `CUR` = `USD` para el producto USA y entonces el
monto en MXN se calcula `títulos × precio × TC` (TC de `--tc`, o el último cierre de
`USDMXN=X` si se omite). Fecha opcional con `--fecha YYYY-MM-DD`. Confirmar el resultado y
mostrar el marcador actualizado. Si el usuario da un precio distinto al de referencia,
registrar el precio real ejecutado, no el de la alerta.

**Del comprobante se toman los títulos y el precio reales**, no lo que estimaba la alerta: GBM
da títulos fraccionarios (p. ej. `0.98979352`) y el total del recibo es `títulos × precio` sin
comisión. La fecha del asiento es la de **ejecución** (la del comprobante), no la de hoy, y el
TC el de ese mismo día. La comisión (0.25%) va aparte del asiento: mencionarla con su monto en
MXN y no meterla en `monto_mxn` salvo que él pida la línea.

## Cuándo reporta un depósito/aporte

```bash
python3 ~/inversiones/dca.py --registrar --aporte 2000
```

## Consultar estado

```bash
python3 ~/inversiones/dca.py --estado
```

## Reglas de decisión (implementadas en dca.py)

- Lunes a jueves 9:00 CDMX: silencio salvo que no haya compra esa semana ISO y exista oferta
  (caída intradía ≤ -1.5%, RSI(14) < 35, o precio ≤ -2% vs SMA5 de 5 cierres previos).
- Viernes 8:45 CDMX: si no compró, reporte obligatorio; si ya compró, resumen semanal.
- Si ya compró y otro día cae ≥ -2.5%, aviso de "extra opcional".
- Asignación: 1 título de SPYM y el resto a NAFTRAC; el sobrante se arrastra.
- La base de cálculo es efectivo registrado + aporte semanal pendiente (mínimo $2,000).

## Crons

- `dca-cazador-lun-jue` — `0 9 * * 1-4`, no_agent, script `dca_semanal.sh`.
- `dca-viernes-obligatorio` — `45 8 * * 5`, no_agent, mismo script.

Los jobs son `no_agent`: stdout vacío = silencio. No convertir a agente ni añadir prompt.

### Si la máquina estuvo apagada a la hora del cron

- El scheduler de Hermes **recupera los jobs perdidos al arrancar** (catch-up) y los reevalúa;
  el DCA corre igual aunque haya pasado la ventana de gracia. No asumir que la semana quedó sin
  evaluar por un downtime: revisar `~/.hermes/logs/agent.log` (`missed its scheduled time ...
  Running now`) y `~/.hermes/cron/output/<job_id>/`, que registra `silent (empty output)`.
- `dca.py --check` **no filtra por hora**: decide por día de la semana + si ya hay compra esa
  semana ISO + si hay oferta. Correrlo tarde es válido, y stdout vacío = "silencio" (sin oferta,
  o no es viernes), nunca un error.

## Cuando pide opinión de inversión (no es una compra del DCA)

Mario pregunta seguido «¿qué compro?», «¿es buen día?», «¿cuál es el mejor ETF?», «esto bajó,
¿se recuperará?». El orden que funciona:

1. **Correr el motor antes de opinar.** `python3 ~/inversiones/analiza.py --ticker <T> --json`
   por candidato y `dca.py --estado` para el marcador. Si la pregunta es por su DCA, la
   respuesta sale de ahí y no de una opinión general.
2. **Nadie predice precio.** A «¿se recuperará?» no se contesta sí ni no: se dan los números
   (cuánto cayó desde el máximo, cuánto necesita para volver, qué la causó) y se dice explícito
   que no hay respuesta. Es la misma línea del «nunca señales de venta».
3. **Distinguir caída de deterioro.** Antes de opinar, ver POR QUÉ cayó: un desplome el día del
   reporte con ventas y guidance al alza es expectativas —el precio ya venía corriendo—, no
   negocio roto. Eso cambia la frase, no la recomendación.
4. **Núcleo vs satélite.** Su núcleo es SPYM + NAFTRAC; lo que le falta es **geografía** (un ETF
   de desarrollados ex-EUA, tipo VEA a 0,03%), no más temático. Satélite: **máximo 5%**, en
   tranchas, con dinero que no necesite.
5. **Compuerta del enganche.** Antes de bendecir cualquier compra: ¿es dinero de la casa? Si sí,
   no va en temáticos ni en cripto. Decirlo una vez, sin sermón.
6. **Vehículo y fiscal.** Todo entra por el **SIC** (GBM cobra 0% de comisión; el costo real es
   el spread de cambio). Ganancia en ETFs del SIC = **10% definitivo** (art. 129 LISR) retenido
   por la casa de bolsa; dividendos de EE.UU. al 10% con **W-8BEN** vigente y 30% sin él. Fuera
   del SIC la ganancia puede irse a la tarifa progresiva y la declara él — decirlo si propone
   esa vía.

Las respuestas de este tipo van con el flujo de `grounded-citations` (ledger + `[n]` + bloque
Sources): son temas con cifras y él las verifica.

### La ventana del mercado, y el reporte que llega tarde

- BMV/SIC opera **8:30–15:00 CST**. Antes de repetir una orden sugerida, mirar la hora: el
  reporte de viernes puede llegar por **catch-up** (máquina apagada) ya cerrada la sesión, y
  entonces la ejecución es del **siguiente día hábil**. Decirlo en la misma respuesta en vez de
  dejar que él lo descubra en la app.
- **«Ya no deja comprar acciones» casi siempre es el horario, no su cuenta.** Fuera de la ventana
  la app rechaza la orden, y él lo lee como un bloqueo. GBM documenta que las órdenes puestas
  fuera de horario se procesan al abrir el mercado, así que si la app **rechaza** en vez de
  dejar la orden en espera hay otra causa (saldo insuficiente, información pendiente en la
  cuenta) y toca pedirle el texto exacto del mensaje antes de diagnosticar. El depósito nunca es
  el problema por la hora: GBM acredita en minutos a cualquier hora.
- **Comprar el producto USA son DOS pasos, no uno.** Primero pasar pesos a saldo en dólares
  dentro de GBM, después comprar. La conversión trae el spread del bróker — ahí está el costo
  real, no en la comisión de 0%. Al decirle cuánto pasar, dar margen sobre `títulos × precio USD
  × TC`: pedirle el monto exacto deja la compra corta.
- El fondeo de GBM se registra como **traspaso interno** de dos lados (`bbva_nomina` →
  `gbm_cta`, `transferencias.interna` con `--direccion` en cada uno): el patrimonio no se mueve.
  Registrarlo y decir en una línea de dónde se asumió que salió el dinero.

## Pitfalls

- No registrar el precio de la alerta si el usuario reporta otro; usar el ejecutado.
- **Una compra sin registrar hace mentir al reporte del viernes.** El cron decide "no has
  comprado esta semana" leyendo la bitácora, así que la compra que él hizo y no me contó sale
  como compra obligatoria pendiente. Antes de repetirle el aviso del viernes, revisar si le
  falta registrar algo: el asiento con fecha del comprobante cubre retroactivamente su semana ISO.
- **El marcador valúa con el precio de `SPYM.MX`**, así que si él tiene el producto USA su
  "rendimiento" mezcla el movimiento del ETF con el del peso. Un +3% del marcador puede ser casi
  todo tipo de cambio: decirlo y no presentarlo como ganancia del ETF (su app muestra el otro número).
- No duplicar la compra de la semana: `dca.py` ya revisa la semana ISO antes de avisar.
- Si se cambia el presupuesto, editar `dca_config.json`, no el script.
- El marcador usa el último precio de Yahoo; si el mercado está cerrado, es el último cierre.
- `monto_mxn` es dinero invertido y `precio` guarda la moneda **original** de la operación
  (USD en las del producto USA), con el TC en la columna `nota`; mantener esa convención al
  añadir filas a mano.
- **El precio en vivo sale del API de Yahoo, no de páginas scrapeadas.** `web_extract` sobre
  Google Finance, CNBC, MarketWatch o stockanalysis puede devolver el **cierre anterior
  cacheado**: en una sesión marcaron 133.6 mientras el precio real era 129 y Mario tenía razón.
  Para el intradía usar `https://query1.finance.yahoo.com/v8/finance/chart/<ticker>?range=1d&interval=1m`
  y leer `meta.regularMarketPrice` + `meta.regularMarketTime` (y el mínimo/máximo del día desde
  la serie de cierres). Si el precio que él da no cuadra, verificar contra el API de Yahoo **y
  su timestamp** antes de contradecirlo; nunca decirle que su cifra está mal apoyándose en una
  fuente que puede estar vieja.
- **Una compra de satélite (acción individual, no SPYM/NAFTRAC) no se registra en la bitácora
  del DCA ni en `fin`.** `compras_semana` de `dca.py` cuenta cualquier fila `tipo=compra` de la
  semana ISO, así que meter p. ej. NVDA haría creer al reporte del viernes que ya se hizo el
  aporte semanal. En `fin` tampoco cuadra: comprar acciones dentro de GBM es mover efectivo a
  posición — no es gasto, y el patrimonio sale de los cortes, no de las transacciones. No existe
  tabla de satélites: ofrecer crearla, no crearla por iniciativa (las tablas de dominios nuevos
  se acuerdan con él).
- **Un aporte que también financia un satélite infla el marcador y la orden.** Si el depósito de
  la semana paga a la vez la compra del DCA y una compra satélite (p. ej. NVDA), registrar el
  depósito completo con `--aporte` deja el dinero del satélite contando como *efectivo*: el
  marcador sube y `dca.py --check` propone una orden con base fantasma (efectivo inflado +
  aporte pendiente) que él no puede ejecutar. Antes de repetir la orden, descontar el costo del
  satélite y decir el **efectivo real**; ofrecer registrar solo la parte que va al DCA y
  confirmar el reparto con él en vez de asumirlo.
