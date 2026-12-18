---
name: google-cloud-cli
version: 1.0.0
author: Cerberus (Hermes Agent)
license: MIT
description: Install, auth, and use the Google Cloud CLI (gcloud).
metadata:
  hermes:
    tags: [gcp, gcloud, google-cloud, api-keys, billing, maps-platform, oauth]
    related_skills: [google-workspace, maps]
---

# Google Cloud CLI (gcloud)

Cuentas de Mario: `<email-redacted>` (Workspace/Gmail; ahí vive la cuenta de facturación cerrada `01E2BC-42752D-2CD813`) y `mariohuertaolivares404@gmail.com` (activa para GCP desde dic-2026). Proyectos, facturación y cuentas de pago NO se comparten entre cuentas de Google: inventaria cada una por separado.

## When to Use

- "Instálate la CLI de Google", gcloud, `gsutil`, `bq`.
- "Qué proyectos tengo activos", habilitar una API, generar una API key restringida.
- Necesita una API de Google Cloud (Maps Platform y similares) y hay que provisionarla.
- NO para Gmail/Calendar/Drive/Docs/Sheets → skill `google-workspace` (son productos distintos, ver abajo).

## Workspace ≠ GCP — dilo explícitamente, es la confusión recurrente

- **Google Workspace** (OAuth: Gmail, Calendar, Drive, Docs, Sheets) y **Google Cloud Platform**
  (proyectos, APIs, cuotas, facturación) son productos separados. Tener la cuenta de correo NO da acceso
  a Maps Platform ni a ninguna API de pago, y los scopes de Workspace no la habilitan.
- **Nunca usar el proyecto de GCP ni credenciales de un empleador (p. ej. BBVA) para trabajo personal.**
  El proyecto y sus llaves son de la empresa: es el mismo conflicto que publicar su código de trabajo en
  el portafolio. Si el usuario lo propone, decirle que no y explicar por qué.

## 1. Instalar como usuario, no como root

Esta máquina pide contraseña para elevar privilegios, así que NO uses el paquete del sistema: baja el
**tarball oficial** y enlaza los binarios en el directorio de ejecutables del usuario, que ya está en PATH.

```bash
mkdir -p ~/.local/share && cd ~/.local/share
curl -fsSL -o gcloud.tar.gz https://dl.google.com/dl/cloudsdk/channels/rapid/downloads/google-cloud-cli-linux-x86_64.tar.gz
tar -xzf gcloud.tar.gz && rm gcloud.tar.gz          # ~90 MB; dale timeout generoso
cd google-cloud-sdk && ./install.sh --quiet --usage-reporting=false --path-update=false --command-completion=false
mkdir -p ~/.local/bin && for b in gcloud gsutil bq; do ln -sf "$HOME/.local/share/google-cloud-sdk/bin/$b" "$HOME/.local/bin/$b"; done
hash -r && gcloud --version
```

Los enlaces en `~/.local/bin` bastan; no edites archivos de perfil del shell del usuario.

## 2. Autenticar desde el celular (device flow)

El login normal intenta abrir un navegador local; con el usuario fuera de la máquina no sirve. Usa:

```bash
# terminal(background=true, pty=true) — SIEMPRE redirige la salida a un archivo
cd ~/.hermes/cache/scratch && exec gcloud auth login --no-launch-browser --update-adc > gcloud-login.log 2>&1
```

Espera unos segundos y **lee el archivo** (`cat ~/.hermes/cache/scratch/gcloud-login.log`): ahí están la URL
de `accounts.google.com/o/oauth2/auth?...` y la petición del código. Pásale **solo la URL** al usuario (la abre
en su celular); cuando devuelva el código, `process_manage(action='submit', data='<código>')` sobre el mismo
`session_id`. Al terminar, la salida del archivo confirma con qué cuenta quedó la sesión. `--update-adc` deja
además las Application Default Credentials.

**No uses `poll`/`log` para leer esa salida, y no mates el proceso "para ver el texto".** gcloud escribe la URL
y el prompt sin salto de línea final, así que el visor por líneas reporta 0 líneas y parece que el proceso no ha
dicho nada — pero sí lo dijo. Peor: matar el proceso termina el flujo, invalida el `state`/PKCE y la URL que
alcanzas a ver en el volcado final **ya no sirve**. Si no ves nada en el archivo, espera y vuelve a leer; no
relances a ciegas.

### Cambiar de cuenta / varias cuentas a la vez

Las sesiones conviven: repetir el login con otra cuenta NO borra la anterior.

```bash
gcloud auth login --no-launch-browser --account=otra@gmail.com --update-adc
gcloud config set account otra@gmail.com        # deja esa como activa
gcloud auth list --format='value(account,status)'   # la activa va marcada con *
```

`--account:` añade `login_hint` a la URL, así el celular preselecciona la cuenta correcta — útil cuando el
usuario tiene varias y es fácil autorizar la equivocada. Tras cambiar de cuenta, **vuelve a inventariar**
proyectos y facturación: son otros, no los mismos.

## 3. Inspeccionar ANTES de prometer nada

```bash
gcloud projects list --format="table(projectId,name,projectNumber,lifecycleState)"
gcloud services list --enabled --project=PROJECT --format='value(config.name)'
gcloud billing accounts list
gcloud billing accounts describe ACCOUNT_ID --format='value(displayName,open)'
```

Regla: antes de decir "sí se puede", comprueba (a) que exista un proyecto usable y (b) que la facturación
esté **abierta**. Una cuenta con `open = False` está cerrada y bloquea cualquier API de pago, por más que
la CLI esté instalada y la sesión activa. Filtra las APIs por lo que importa en vez de listarlas todas,
p. ej. con `grep -iE 'maps|routes|places|geocod'` sobre la salida del segundo comando.

## 4. Provisionar una API de pago (caso Maps Platform)

1. Requiere **cuenta de facturación abierta con tarjeta**, aunque el uso caiga dentro del crédito mensual
   gratis. Es el único requisito que no se puede saltar; sin él la API responde error.
2. Elegir el proyecto (en la cuenta `...404`: `netflix-mario-huerta` y `gen-lang-client-0087443059`; `mxrio404` pertenece a la cuenta vieja) y habilitar la API:
   `gcloud services enable routes.googleapis.com --project=PROJECT` (o `directions`/`geocoding`/`places`).
3. Crear una key **restringida** y guardarla en el almacén de secretos del agente, junto a las demás
   claves de servicio — nunca en un repositorio, en un chat ni en un documento compartido. Nombre sugerido:
   `GOOGLE_MAPS_API_KEY`.
4. Conectar el consumidor: el skill `maps` trabaja con OSM/OSRM; para tiempos de transporte público reales
   hay que cambiarle el backend a la Routes API usando esa key.

## 5. Si la tarjeta no entra: errores `OR-CCSEH-*`

Al agregar la tarjeta en la consola puede salir `Se produjo un error inesperado… [OR-CCSEH-16]` (o
`OR-CCSEH-21`). Viene de **Google Payments**, no de Cloud: la cuenta de facturación se queda *cerrada*,
sin forma de pago y "sin pagos automáticos / en pruebas". No lo pelees desde la CLI — el alta es del lado
del usuario; tu trabajo es decirle qué hacer y verificar después.

**No existe comando de gcloud para crearla.** `gcloud billing accounts` solo tiene
`list` / `describe` / `*-iam-policy-binding`; no hay `create`, y menos una forma de dar de alta una tarjeta.
Crear la cuenta de facturación y capturar la forma de pago es **solo en la consola**
(`console.cloud.google.com/billing/create`), y los datos de tarjeta los teclea el usuario — nunca los pidas,
los recibas ni los escribas tú. La ruta que se le dicta es: crear la cuenta (país, tipo, dirección idéntica a
la de la tarjeta, RFC si lo pide) → verificar la tarjeta en `payments.google.com` → ligar el proyecto.

Causas, en orden de probabilidad:

1. El banco rechaza el cargo de verificación (típico en tarjetas mexicanas).
2. Los datos del perfil de pago no coinciden **exactamente** con la tarjeta: nombre y dirección deben ser
   idénticos a los registrados por el banco (revisa la dirección del perfil, puede traer una vieja).
3. Tarjeta de débito — una de crédito pasa más fácil.
4. Error transitorio; el propio mensaje dice "inténtelo de nuevo más tarde".

Orden de arreglo que se le indica al usuario:

1. Reintentar una vez tal cual.
2. Verificar la tarjeta en `payments.google.com` (con 2FA completo) y **después** ligarla en Cloud.
3. Pedir al banco que autorice los cargos de Google / Google Cloud.
4. Probar otra tarjeta de crédito.
5. Abrir caso con Cloud Billing Support — lo desbloquean a mano.

Después, confirmar del lado agente (`gcloud billing accounts list` → `OPEN = True` y
`gcloud billing projects list --billing-account=...`) antes de seguir con APIs o keys. Que el deploy o la
sesión digan "ok" no prueba que la facturación quedó abierta.

## Pitfalls

- Las claves de **AI Studio (Gemini)** que ya viven en el entorno del agente sirven para el modelo, NO
  para Maps. No las reutilices ni las presentes como si fueran de mapas.
- No asumas que existe una key de mapas: revisa el inventario de claves del agente antes de afirmarlo.
- La sesión de gcloud caduca o se puede revocar: si `gcloud auth list` sale vacío, repite el paso 2 en vez
  de diagnosticar permisos.
- No gastes llamadas peleando con el panel de direcciones de Google Maps en una sesión automatizada
  (carga origen y destino pero no pinta los tiempos): entrega el deep link
  `https://www.google.com/maps/dir/?api=1&origin=<A>&destination=<B>&travelmode=transit` y que el usuario
  lea ahí el tiempo oficial. Detalle en el skill `maps`.
- Al reportar el inventario, di también qué **no** está: "8 proyectos, ninguno con APIs de mapas
  habilitadas" es más útil que la lista sola.
- Las cuentas de facturación son **por cuenta de Google**, no por máquina ni por proyecto: al cambiar de
  cuenta hay que crear facturación nueva; la de la cuenta anterior no se hereda y sigue cerrada. Verifica
  siempre `gcloud billing accounts list` **después** del cambio de cuenta, no lo asumas.
- `gcloud billing accounts list` puede devolver salida **vacía** por límite de peticiones (HTTP 429), no
  porque no existan cuentas. Antes de decirle al usuario "no tienes ninguna", repite el comando tras una
  pausa y confírmalo por otra vía (`gcloud billing projects describe PROYECTO` → `billingEnabled`).

## Verification

```bash
gcloud --version
gcloud auth list --format='value(account,status)'   # debe listar la cuenta activa
gcloud projects list --format='value(projectId)' | wc -l
```
