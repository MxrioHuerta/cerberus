---
name: cloudflare-tunnel
version: 1.1.0
author: Hermes Agent
license: MIT
description: Use when publishing a site or service on Cloudflare.
metadata:
  hermes:
    tags: [cloudflare, cloudflared, tunnel, dns, systemd, networking]
    related_skills: [hermes-agent]
---

# Cloudflare Tunnel (cloudflared)

Objetivo: publicar un servicio de `127.0.0.1:PUERTO` en un hostname de un dominio del usuario
(ej. web.mxrio.dev) sin abrir puertos en el router. Cuenta Cloudflare: Mario (dominio mxrio.dev).

## When to Use

- Sitio estático público (portafolio, landing, docs): usar **Cloudflare Pages** (sección 8), no el
  túnel — no depende de que la laptop esté encendida ni parpadea si reinicia.
- El usuario quiere exponer una página o servicio local a internet ("página x", "publícalo",
  "mándalo a mi dominio") sin abrir puertos ni tocar el router.
- Pide "instalar las herramientas de Cloudflare", cloudflared, o un túnel/Zero Trust.
- Hay que montar un hostname de un dominio suyo (mxrio.dev) sobre un proceso local, con arranque al
  boot y sin sudo.

Si el servicio ya está detrás de otro proxy (nginx, Caddy) o el dominio no está en Cloudflare, dilo
antes de empezar: el CNAME automático de `tunnel route dns` solo funciona con la zona en esa cuenta.

## 1. Instalar sin sudo

En mxrio-CERBERUS `sudo` pide password, así que NO usar apt/deb. Bajar el binario estático:

```bash
mkdir -p ~/.local/bin && cd ~/.hermes/cache/scratch
curl -fsSL -o cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
install -m 755 cloudflared ~/.local/bin/cloudflared
cloudflared --version
```

`~/.local/bin` ya está en el PATH y no requiere privilegios.

## 2. Autenticación (una sola vez)

```bash
cloudflared tunnel login   # imprime una URL de dash.cloudflare.com/argotunnel
```

Espera interacción del usuario en el navegador de la MISMA máquina (el callback es a localhost).
Lánzalo en background con `pty=true` y lee la URL del log/tee; no la abras tú. Al autorizar, el
proceso termina solo y deja `~/.cloudflared/cert.pem` (contiene el API token del túnel: no imprimirlo
ni pegarlo en el chat). Verificación: `ls -l ~/.cloudflared/cert.pem`.

El proceso desaparece en cuanto el usuario autoriza: si `ps -p <pid>` ya no lo encuentra, NO es un
fallo — comprueba `cert.pem` (y el final del log, `You have successfully logged in`) antes de
relanzar; relanzarlo abre un flujo nuevo y confunde al usuario que ya autorizó.

## 3. Crear túnel + DNS

```bash
cloudflared tunnel create NOMBRE          # guarda <UUID>.json en ~/.cloudflared
cloudflared tunnel route dns NOMBRE sub.dominio.tld
```

Usar un subdominio para pruebas; el dominio raíz queda libre. El CNAME se crea automáticamente.

## 4. config.yml

`~/.cloudflared/config.yml`:

```yaml
tunnel: <UUID>
credentials-file: /home/mxrio/.cloudflared/<UUID>.json
ingress:
  - hostname: sub.dominio.tld
    service: http://127.0.0.1:8080
  - service: http_status:404     # catch-all obligatorio
```

## 5. Durabilidad: systemd --user (sin sudo)

En esta máquina `Linger=yes` y `systemctl --user is-system-running` = running, así que los servicios
user sobreviven logout y arrancan al boot. Desde un shell no interactivo hay que exportar
`XDG_RUNTIME_DIR=/run/user/$(id -u)` o systemctl falla.

Dos unidades en `~/.config/systemd/user/`: una para el origen (ej. `python3 -m http.server 8080
--bind 127.0.0.1` con `WorkingDirectory`), otra para el túnel:

```ini
[Unit]
Description=Cloudflare Tunnel ...
After=network-online.target mxrio-web.service
Wants=network-online.target mxrio-web.service
[Service]
Type=notify
ExecStart=/home/mxrio/.local/bin/cloudflared --no-autoupdate tunnel --config /home/mxrio/.cloudflared/config.yml run NOMBRE
Restart=on-failure
RestartSec=5
[Install]
WantedBy=default.target
```

`Type=notify` es correcto: cloudflared hace sd_notify. Nunca `--autoupdate` en unidad systemd.

```bash
systemctl --user daemon-reload && systemctl --user enable --now A.service B.service
```

## 6. Verificar de verdad

- `systemctl --user is-active/is-enabled` para ambas unidades.
- `cloudflared tunnel list` → debe mostrar conexiones (`1xlax13`, etc.). Sin CONNECTIONS = no conectó.
- `curl -sI https://sub.dominio.tld/` → HTTP/2 200 con `server: cloudflare`, y comprobar con grep
  que el cuerpo es la página real (no un challenge de Cloudflare).
- Reiniciar la unidad del túnel y repetir el curl: prueba que `Restart`/arranque funcionan.

## 7. Añadir un hostname a un túnel YA existente (el caso normal de Mario)

Mario ya tiene `mxrio.dev` montado. **No crear un túnel nuevo**: reusar el existente.
Topología conocida (verificar con los comandos de abajo, puede cambiar):

- Túnel `mxrio-web`; config `~/.cloudflared/config.yml`; credenciales `~/.cloudflared/<UUID>.json`;
  cert `~/.cloudflared/cert.pem`.
- Hostnames activos: `fin.mxrio.dev` → `127.0.0.1:8090` (FastAPI en contenedor), `live.mxrio.dev`
  → `127.0.0.1:8099` (`livectl`, panel webcam).
- Páginas estáticas viven en `~/sites/<nombre>/` servidas por `python3 -m http.server` bajo
  systemd --user (ej. `mxrio-web.service`).

Pasos para añadir `sub.mxrio.dev`:

1. Respaldar el config: `cp ~/.cloudflared/config.yml ~/.cloudflared/config.yml.bak-$(date +%Y%m%d-%H%M%S)`.
2. Insertar el bloque `ingress` del nuevo hostname **ANTES** del catch-all `- service: http_status:404`
   (Cloudflare evalúa en orden; después del 404 nunca llega).
3. Crear el CNAME reusando el túnel existente: `cloudflared tunnel route dns mxrio-web sub.mxrio.dev`
   (el nombre del túnel, NO `create`).
4. Montar el origen: `mkdir -p ~/sites/<nombre>` + unidad systemd --user de `http.server` en un
   puerto libre, y reiniciar/`daemon-reload` la unidad del túnel para que relea el config.
5. Verificar con los comandos de la sección 6.

Para inspeccionar antes de tocar nada: `cat ~/.cloudflared/config.yml`, `ls ~/sites/`,
`systemctl --user list-units --type=service | grep -iE 'web|site|http|tunnel'`, `ss -ltnp | grep 127.0.0.1`.

**Elección de hostname para un tercero:** si la página es la marca profesional de otra persona
(portafolio que va a LinkedIn), un subdominio del dominio personal del usuario (`carmen.mxrio.dev`)
se lee como "proyecto de un amigo", no como su marca. Ofrecer subdominio del usuario para arrancar
(gratis, inmediato) y mencionar el dominio propio de la persona (~250 MXN/año) si va en serio — la
migración es mover la misma carpeta. NO comprar ni registrar dominio sin que Mario lo pida explícito.

## 8. Sitios estáticos: Cloudflare Pages (preferido para público)

Para un sitio estático que debe estar siempre en línea (portafolio, landing), usar Cloudflare Pages
en vez del túnel: el túnel cuelga de la laptop y la página se cae si la máquina reinicia o duerme,
justo cuando alguien la abre. El tráfico en Pages es ilimitado (nunca factura por ancho de banda).
El túnel/secciones 1-7 siguen siendo para herramientas internas (fin.mxrio.dev, live.mxrio.dev).

Receta completa en `references/cloudflare-pages.md`: instalar wrangler (con el workaround de npm
para esbuild/workerd), login por *device flow* cuando Mario está de viaje, cuenta/dominio y deploy.

## Pitfalls

- Antes de proponer hosting genérico (GitHub Pages, dominio nuevo) para publicar algo, revisar la infra
  que el usuario YA tiene: espera reusar `mxrio.dev`. Revisar `~/.cloudflared/config.yml`, `~/sites/` y
  las unidades systemd --user primero.
- Puerto ocupado por un proceso de prueba previo: matarlo antes de `enable --now` del servicio.
- No hay `docker compose` en esta máquina; si se prefiere contenedor, es `docker run` (mxrio está en
  el grupo docker) y hay que montar `~/.cloudflared` para que vea cert.pem/credenciales.
- Los túneles gestionados por dashboard usan `tunnel run --token <token>`; este flujo es
  localmente gestionado (cert.pem + config.yml), no mezclar ambos.
