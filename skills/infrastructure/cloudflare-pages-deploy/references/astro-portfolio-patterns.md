# Portafolio Astro: bilingüe (ES/EN) + tema claro/oscuro

Estructura que ya usa el portafolio de Mario en `~/dev/projects/portfolio`.

## Contenido en un módulo por idioma

- `src/data/site.ts` exporta los tipos (`Project`, `Experience`, `Certificate`, `SkillGroup`, `Ui`,
  `Content`), un objeto `content: Record<Lang, Content>` con las entradas `es` y `en`, y `defaultLang`.
- Cada `Content` trae TODO lo que el idioma cambia: `site`, `ui` (títulos de sección, textos del hero,
  etiquetas de nav y botones) y los arrays `experience` / `certificates` / `skillGroups` / `projects`.
- El markup no lleva texto duro: cada cadena sale de `ui`. Si aparece texto literal en un `.astro`,
  se va a quedar sin traducir.
- Rutas de media y datos que NO cambian con el idioma (imágenes de proyecto, `social`, notas de prensa)
  se extraen a `const` compartidas y se referencian desde ambos idiomas — si se duplican, una imagen
  se actualiza en un idioma y en el otro no.

## Rutas y componentes

- Un solo componente `src/components/Home.astro` con `Props { lang: Lang }` que renderiza la página
  completa (header, secciones, footer).
- `src/pages/index.astro` → `<Home lang="es" />`; `src/pages/en/index.astro` → `<Home lang="en" />`.
  Sin config de i18n de Astro: carpetas a mano, más simple y predecible.
- Los componentes hijos reciben las cadenas ya resueltas por props (`ui`, `pressLabel`), no importan el
  contenido.
- En `Base.astro`: `<html lang={lang}>` y enlaces `rel="alternate" hreflang="es"|"en"|"x-default"`.

## Tema claro/oscuro

- Script `is:inline` en el `<head>` (antes del primer pintado, evita el destello): lee
  `localStorage.theme`; si no es `"light"`/`"dark"`, resuelve con
  `matchMedia("(prefers-color-scheme: light)")` y escribe `document.documentElement.dataset.theme`.
- CSS: valores oscuros en `:root` + `color-scheme: dark`; bloque `[data-theme="light"]` con los mismos
  tokens + `color-scheme: light`. Como el JS siempre deja un `data-theme` explícito, no hacen falta
  reglas `@media (prefers-color-scheme)`.
- Botón con dos SVG (`.i-sun` / `.i-moon`) alternados por CSS según `[data-theme="light"]`, y un
  listener delegado que hace el toggle y persiste en `localStorage`.
- **Legibilidad en claro**: todo color fijo pensado para fondo oscuro (p. ej. el texto del botón
  primario) debe pasar a `var(--bg)`. Revisa los hexadecimales sueltos antes de dar el tema por bueno;
  en claro quedan texto oscuro sobre fondo oscuro.

## Editar contenido sin romper nada

- **El proyecto NO está en git**: antes de tocar `src/data/site.ts` haz
  `cp src/data/site.ts src/data/site.ts.bak-$(date +%Y%m%d-%H%M%S)`. No hay commit que deshaga un
  patch mal aplicado ni una edición a medias.
- **Las cadenas se repiten entre `es` y `en`**, así que un `patch` anclado en una línea suelta es
  ambiguo y el tool lo rechaza. Ancla el `old_string` en la línea vecina que **sí** distingue el
  idioma — el `location:` que acompaña al `role:` sirve, porque la ciudad difiere por idioma — y
  repite la edición explícitamente en el otro bloque.
- **Edita siempre los DOS bloques.** Un cambio solo en `es` deja el sitio bilingüe mintiendo, y es
  el error que más se cuela porque el build no se queja.
- **Verifica con build + grep, no a ojo**: `npx astro build`, y luego confirma que el texto nuevo
  aterrizó en ambos idiomas —
  `grep -o '<fragmento>' dist/index.html dist/en/index.html`. El build pasa aunque hayas olvidado un
  idioma; el grep es lo único que lo detecta.
- El CV vive en `public/cv/<Nombre>-CV.pdf` (el build copia `public/` a `dist/`): al regenerarlo,
  sustitúyelo ahí y vuelve a construir; deja copia del anterior por si el usuario prefiere revertir.

## Verificación

- Cache-bust siempre: `curl -s "https://mxrio.dev/?cb=$(date +%s)"`. Comprueba `<html lang>` y un
  fragmento del texto nuevo en `/` y `/en/`.

## Diseño de las secciones

- Timeline de experiencia: `ol.timeline` con punto por ítem; el empleo actual lleva clase `current`
  (punto de acento) — útil cuando hay dos trabajos vigentes a la vez.
- Tarjetas de proyecto, galería de miniaturas y normalización de imágenes: ver la sección de imágenes
  en SKILL.md.
- El retrato del usuario va en "Sobre mí" a 3:4 (~720x960) junto al texto; si no hay imagen, se
  renderiza condicional y el bloque no se rompe.
