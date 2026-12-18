# Cloudflare Pages + wrangler (sitios estáticos en mxrio.dev)

## Cuándo

Sitio estático público (portafolio, landing, docs build) que debe estar siempre en línea. Preferir
Pages sobre colgar el sitio del túnel de la laptop: Pages no depende de que la máquina esté
encendida y el tráfico es ilimitado. El túnel (secciones 1-7 del SKILL) sigue siendo para servicios
internos (fin.mxrio.dev, live.mxrio.dev).

## 1. Instalar wrangler

```bash
npm install -g wrangler
```

**Pitfall npm:** el npm de esta máquina bloquea los postinstall de `esbuild` y `workerd`
(config `allowScripts`), y sin sus binarios `wrangler dev` no arranca. Reinstalar permitiéndolos:

```bash
npm install -g --allow-scripts=esbuild,workerd wrangler
```

Verificar que bajaron los binarios:

```bash
P=$(npm config get prefix)
ls "$P"/lib/node_modules/wrangler/node_modules/@cloudflare/workerd-linux-64/bin/workerd
ls "$P"/lib/node_modules/wrangler/node_modules/@esbuild/linux-x64/bin/esbuild
wrangler --version
```

`npm config get prefix` apunta al node gestionado por Hermes y su `bin` ya está en PATH, así que el
global install queda disponible sin sudo. No confundir con `cloudflared` (la CLI de túneles, que ya
vive en `~/.local/bin/cloudflared`): son binarios distintos.

## 2. Login cuando Mario está de viaje (device flow)

`wrangler login` normal levanta un callback en `localhost:8976` → **NO funciona** si el usuario
autoriza desde el teléfono (su localhost no es el de la laptop). Usar el OAuth Device Grant:

```bash
wrangler login --device --browser=false
```

Imprime una URL (`https://dash.cloudflare.com/oauth2/device/verify`) y un código de 8 caracteres,
válido 5 min. Lanzarlo en background redirigiendo a un log y pasarle la URL + el código al usuario;
el proceso queda haciendo polling y termina solo al aprobar. Ejemplo:

```bash
cd ~/.hermes/cache/scratch && (wrangler login --device --browser=false > wr-login.log 2>&1 &)
sleep 8; cat wr-login.log   # aquí salen la URL y el código para el usuario
```

Verificar sesión: `wrangler whoami` (email + Account ID + scopes).

## 3. Cuenta y dominio (verificado en esta máquina)

- Cuenta: `<email-redacted>`, Account ID `<account-id>`.
- Zona: `mxrio.dev`, Zone ID `<account-id>`, estado `active`.
- El token OAuth vive en `~/.config/.wrangler/config/default.toml`; incluye scopes `pages`, `zone`,
  `ssl_certs`. **No imprimirlo ni pegarlo.**
- Comprobar rápido la zona: `curl -s "https://api.cloudflare.com/client/v4/zones?name=mxrio.dev" -H "Authorization: Bearer $TOK"`.

## 4. Deploy (sintaxis de referencia — no ejecutada aún en esta máquina)

```bash
wrangler pages project create <nombre>
wrangler pages deploy <dir> --project-name <nombre>
wrangler pages dev <dir>                       # preview local
wrangler pages domain add <dominio> --project-name <nombre>   # custom domain; la zona ya está en la cuenta → CNAME automático
```

Como la zona `mxrio.dev` está en la misma cuenta, el dominio custom sale con el CNAME de Pages sin
tocar DNS a mano. Aún no se ha corrido un deploy real: validar los flags contra `wrangler pages --help`
antes de darlo por bueno.
