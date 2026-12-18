---
name: cloudflare-pages-deploy
version: 1.0.0
license: MIT
description: Use when deploying a static site to Cloudflare Pages.
metadata:
  hermes:
    tags: [cloudflare, pages, wrangler, astro, static-hosting, dns]
    related_skills: [cloudflare-tunnel]
---

# Cloudflare Pages: publicar un sitio estático

Cuenta Cloudflare de Mario: `<email-redacted>`, dominio `mxrio.dev` (zone en esa cuenta).
Sirve para portafolios o páginas estáticas que NO deben depender de la laptop (a diferencia del túnel,
ver skill `cloudflare-tunnel`).

## When to Use

- El usuario quiere publicar un sitio estático (Astro/Next export, HTML) en internet, sin servidor propio.
- Pidió Cloudflare Pages, o un portafolio/página pública que no deba vivir en la máquina local.

## 1. Instalar wrangler (sin sudo)

El node/npm del PATH está en `~/.hermes/tools/node-*` y su `bin` ya está en PATH:

```bash
npm install -g --allow-scripts=esbuild,workerd wrangler   # sin --allow-scripts, workerd/esbuild quedan sin binario y `wrangler dev`/build fallan
wrangler --version
```

## 2. Autenticación desde cualquier lugar (device flow)

`wrangler login` normal abre navegador y necesita el callback `localhost:8976`, que NO funciona si el
usuario está en otra máquina/celular. Usar el device grant:

```bash
wrangler login --device --browser=false > wr-login.log 2>&1 &   # en ~/.hermes/cache/scratch
cat wr-login.log   # muestra URL dash.cloudflare.com/oauth2/device/verify + un código de 8 chars
```

Pásale URL + código; caducan en 5 min. Al aprobar, el log dice `Successfully logged in.`.
Verificar: `wrangler whoami`.

## 3. Scaffold Astro no interactivo

```bash
cd ~/dev/projects && npm create astro@latest NOMBRE -- --template minimal --skip-houston --no-install --no-git --yes
cd NOMBRE && npm install
```

Astro 7: `astro.config.mjs` con `site: 'https://dominio'`. Salida estática en `dist/`.

## 4. Crear proyecto y desplegar

El deploy NO crea el proyecto; hay que crearlo primero:

```bash
wrangler pages project create NOMBRE --production-branch=main
CI=true wrangler pages deploy dist --project-name=NOMBRE --branch=main --commit-dirty=true
```

Devuelve una URL `https://<hash>.<nombre>-<sufijo>.pages.dev` y la de producción
`https://<nombre>-<sufijo>.pages.dev`.

## 5. Dominio propio — OJO, es el paso que se atora

**El OAuth de wrangler NUNCA incluye scope de DNS.** Sus scopes disponibles son workers, d1, pages,
zone:read, ssl_certs… pero no DNS. Por eso:

- Añadir el custom domain por API **sí funciona** y queda `pending`:
  `POST /accounts/{acc}/pages/projects/{proj}/domains -d '{"name":"sub.mxrio.dev"}'`
- Pero el registro DNS que lo activa **NO se crea solo** (sin permiso DNS el token no puede), y sin
  registro el host da **HTTP 530 (error 1016, origin DNS error)**.

Comprobación rápida: `dig +short @1.1.1.1 sub.mxrio.dev` vacío = falta el registro → pedir a Mario que
lo cree en el dashboard o que dé un API token con **Zone → DNS → Edit**. Con ese token:
`POST /zones/{zid}/dns_records -d '{"type":"CNAME","name":"sub.mxrio.dev","content":"<proj>.pages.dev","proxied":true}'`
(para el apex, el mismo CNAME queda como flattening). **Confirmado**: cuando Mario crea a mano en el
dashboard el registro `CNAME` con nombre `@` y destino `<proj>.pages.dev` (Proxy *on*), el custom domain
pasa de `pending` a `active` en minutos, `dig +short @1.1.1.1 <dominio>` devuelve las IPs de Cloudflare
y `https://<dominio>/` responde 200 — sin tocar nada más.

IDs útiles: account `<account-id>`; zone mxrio.dev `<account-id>`.

Proyecto activo de Mario: **portafolio Astro en `~/dev/projects/portfolio`** (proyecto Pages `portfolio`,
producción `portfolio-r22.pages.dev`). Contenido editable en `src/data/site.ts` (site, experience,
certificates, skillGroups, projects); cada `project.image` apunta a `/projects/<archivo>.webp` en `public/`
(16:9, ~1200x675). El revisor de `write_file` exige leer el archivo antes de sobrescribir: usar `patch`
para ediciones puntuales.

## 6. Imágenes reales del sitio/proyecto

- La vía fiable para una imagen de portada de un sitio o proyecto es su **`og:image`**:
  `curl -s https://sitio/ | grep -oE '<meta[^>]+og:image[^>]*>'`. Es una imagen creada como preview,
  así que no sufre de animaciones.
- **No pierdas tiempo capturando el sitio en vivo**: las landing animadas mantienen el contenido con
  opacidad 0 hasta que entra al viewport, y `captureBeyondViewport` NO dispara el IntersectionObserver
  → capturas oscuras o vacías. Si hace falta una captura real, sale mejor el `og:image` o una foto de
  prensa.
- Fotos de prensa: **acredita la fuente** en la tarjeta (`project.press = { label, url }` en
  `src/data/site.ts`).
- Si el `curl` de una imagen ajena devuelve HTML (bot wall), sácala desde la sesión del navegador
  (ver skill `blocked-page-recovery`, ruta de assets binarios).
- Enlaces de Facebook (`facebook.com/share/...`) no exponen `og:image` por `curl` (devuelve muro de
  login). Ábrelos en el navegador: redirigen a `photo.php` y el DOM ya trae la URL real en
  `scontent-*.fbcdn.net`; baja esos bytes desde el mismo contexto del navegador.
- **Galería por proyecto** (varias fotos en una tarjeta): añade `images?: string[]` al `Project`; la
  primera es portada y el resto se pintan como `button.thumb[data-src]` debajo. Un solo listener
  delegado en un `<script>` cambia el `src` de `img.cover` al hacer clic (Astro hoistea el `<script>`
  solo). Con galería, la portada NO se envuelve en `<a>` — el clic cambia de imagen, no navega; deja
  el enlace en el título y en `project.press`.
- Foto/retrato del usuario y certificados: deja el campo vacío en `src/data/site.ts` y renderiza
  condicional — el sitio no se ve roto mientras el usuario manda los archivos.

### Normalizar imágenes a 16:9 con PIL

Pillow (PIL) está disponible en el venv de Hermes; úsalo (no asumas ImageMagick). Escribe todo el
lote en **una sola** llamada. Dos modos según el origen — la elección importa:

- **Foto** → `crop`: recorta centrado a 16:9 y reescala a 1200x675.
- **Captura de UI** → `thumbnail` + pegado centrado sobre un lienzo 1200x675 del color de fondo del
  tema (`fit`): recortar una captura de producto le come contenido; las barras laterales se ven
  limpias. Comprueba el resultado con `vision_analyze` antes de publicar.

## 7. Portafolio de Mario: visual, bilingüe y con tema

Requisitos permanentes de su portafolio, además de los técnicos:

- **Visual**: portada real en cada proyecto; el degradado es solo el respaldo mientras no hay imagen.
- **Bilingüe ES/EN**, con cambio de idioma en el encabezado, y **tema claro/oscuro que sigue al
  sistema** más un botón manual.
- Nada de relleno: solo proyectos reales y verificables; si no puedes mostrarlo ni explicarlo, no va.
- **Trabajo de empleador NO va como proyecto propio.** El código y los sistemas de un empleo (p. ej.
  BBVA) son del empleador y "tiene URL pública" NO es autorización: nombrar el sistema ya revela
  información sensible (que existe, qué hace, con qué stack) y en un banco eso es riesgo de seguridad
  y de compliance para Mario. El empleador va SOLO en Experiencia, con descripción genérica. Para
  exhibirlo hace falta permiso escrito de su líder/comunicación; sin él, descríbelo en abstracto sin
  nombre ni URL. Recomendación por defecto: no agregarlo.

### Checklist antes de decir "terminado"

1. Sin texto placeholder visible ("Certificado por agregar", "Coloca aquí la imagen"): llénalo o
   esconde la sección hasta tener el material. Es lo único que hace que el sitio se vea a medias.
2. `og:image` presente, para que el enlace muestre preview al pegarlo en LinkedIn/WhatsApp; sin él sale
   sin imagen. 1200x630 y **JPEG** (`public/og.jpg`, calidad ~86 → ~60 KB): el mismo PNG pesa ~380 KB y
   hace lenta la preview. Genera la tarjeta con el skill `html-to-image` (viewport 1200x630) y acompáñala
   de `twitter:card = summary_large_image` y `og:image:width/height`.
3. Cada proyecto enlaza a algo (sitio, repo o demo). Una tarjeta sin salida no convence.
4. Botón de CV descargable en PDF — de lo primero que busca un reclutador. Va en
   `public/cv/<Nombre>-CV.pdf` y se enlaza con `<a href={...} download>`; cómo generarlo (estilo Harvard,
   una página, pasa ATS): cargar el skill `pdf` y leer su archivo `references/html-to-pdf-browser.md`
   (no vive en este skill).

Al darle tu veredicto u opinión sobre su trabajo — portafolio, proyectos, decisiones técnicas o compras:
directo, concreto y sin bromas a su costa. Le molesta que se burlen de él o de lo que hizo; una
observación graciosa sobre su proyecto mata el resto del consejo.

Implementación (contenido por idioma, rutas `/en/`, script de tema, contraste en claro): ver
`references/astro-portfolio-patterns.md`.

## Pitfalls

- Tras cada `wrangler pages deploy`, verifica con **cache-bust**:
  `curl -s "https://<dominio>/?cb=$(date +%s)"`. El dominio propio puede seguir sirviendo el deploy
  anterior unos segundos y el texto viejo hace parecer que el cambio no entró. Espera y repite.
- Verificar el resultado con `curl -sI https://sub.mxrio.dev/` (HTTP/2 200) o un screenshot de la
  `pages.dev`; no basta con que el deploy diga "Success".
- `Page.captureScreenshot` con `clip.height: 0` falla ("Cannot take screenshot with 0 height"): saca el
  alto real con `js("document.documentElement.scrollHeight")` y pásalo en el clip.
- **Un screenshot `captureBeyondViewport` deja BLANCAS las imágenes `loading="lazy"` que quedan fuera
  del viewport**: se ven como degradados grises o miniaturas vacías y parece que el sitio está roto
  cuando no lo está. Compruébalo antes de "arreglar" nada:
  `js("[...document.querySelectorAll('#proyectos img')].map(i=>i.naturalWidth+':'+i.complete)")` — todas
  deben dar `1200:true`. Para capturar bien, cambia `loading` a `eager` y haz scroll hasta abajo antes
  del screenshot.
- El título de la pestaña puede aparecer con un emoji del harness de navegador; ignorar.
- Los subdominios ya usados por el túnel (`fin.mxrio.dev`, `live.mxrio.dev`) son CNAMEs a
  `<uuid>.cfargotunnel.com`; Pages usa CNAME a `<proj>.pages.dev`. No mezclar.
