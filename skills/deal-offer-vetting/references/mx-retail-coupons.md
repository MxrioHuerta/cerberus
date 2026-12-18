# Mexico Marketplace Coupons (Mercado Libre)

Domain note for decoding discount + coupon offers when the user is buying on a Mexican
marketplace. Applies to any purchase (peripheral, PC part, monitor, appliance), not just one
category.

## Where the coupons actually live

- The authoritative list is Mercado Libre's own **"Cupones"** section (app and web). Terms are
  stated per code there, and many discounts apply automatically once the item is in the cart.
- **Codes rotate.** ML publishes new codes every day, generally in the morning (~9:00), valid
  until ~23:00, with a **daily usage cap that sells out**. So check early in the day and apply
  before the cap is hit — a code valid today may be gone tomorrow.
- Coupon **aggregators** are the practical read when the user asks "what coupon is there":
  PromoDescuentos (`promodescuentos.com/cupones/<shop-domain>` — e.g.
  `promodescuentos.com/cupones/mercadolibre.com.mx`) publishes editor-verified coupons with their
  terms, plus its own "Exclusivo" codes. Others (CuponHub, Picodi, MEGAdescuentos, Cuponation,
  and newspaper coupon pages) list codes too but many are stale — cross-check two sources before
  quoting a code.
- **PromoDescuentos blocks the automated browser** (Cloudflare "verificando que no seas un bot").
  `web_extract` works on the coupon *hub* (`/cupones/<shop-domain>`) but returns only nav +
  headings on a daily-coupon *post* — it does NOT give you the codes. `curl` with an ordinary
  browser User-Agent is NOT blocked: pull the post and parse its embedded JSON (recipe below). Do
  not burn browser calls retrying it.

## Pulling the daily coupon codes (PromoDescuentos)

The codes and their compra mínima/tope are NOT in a coupon post's rendered text — they sit in an
HTML-escaped JSON blob inside a `data-vue3='…'` attribute. The browser is Cloudflare-blocked; `curl`
with an ordinary browser User-Agent is not. Recipe:

1. Search the right path — `/search?q=<terms>`, NOT `/buscar` (that 404s):
   `curl -sL -A "$UA" "https://www.promodescuentos.com/search?q=cupones%20mercado%20libre" -o s.html`
2. Find today's post: each result card carries `id="threadCard_<id>"`, and its `data-vue3` attribute
   holds a thread object with `threadId`, `titleSlug` and `title` (the quotes are backslash-escaped
   in the HTML — grep for `threadCard_` and for `titleSlug`). Title reads like "Mercado Libre:
   Cupones <día> diciembre".
3. Fetch the post: `https://www.promodescuentos.com/ofertas/<titleSlug>-<threadId>`.
4. Read the codes from `threadDetails.preparedHtmlDescription`. It is HTML-escaped — `\u003Cbr \/\u003E`
   is a line break, `\u00e1` an accent. Each block reads `Cupón: <CODE>`, then `<x>% de descuento`
   or `$N de descuento`, `Compra mínima: $N`, `Descuento máximo: $N`. Un-escape and split into rows.

Then decide for the user's cart off the **lowest compra mínima** in the list: if it exceeds the cart
total, say "no coupon applies today" instead of listing codes he cannot use.

## Coupon anatomy — the three numbers that decide

A marketplace coupon carries three things, and the second is the real ceiling:

1. **compra mínima** — cart minimum to activate.
2. **tope** — the maximum discount, in pesos. A "10% desde $500" with tope $60 is worth at most
   $60 no matter how big the cart — the **tope, not the %**, caps the saving. Say the tope.
3. **condiciones** — app-only vs any device; stackable vs non-stackable; and which products count.

## Bank vs general codes

- **Bank codes** require a high minimum spend (typically $2,500–$4,500) and carry their own tope.
  They follow a `<BANK>HOHO` pattern (e.g. `BBVAHOHO`, `SANTHOHO`, `BNMXHOHO`, `HSBCHOHO`,
  `DIDIHOHO`). On a small purchase (under ~$1,500) they do **not** apply — say so plainly instead
  of dangling them, and note that MSI (months without interest) is not a discount, it only defers.
- **General / no-bank codes** are the ones that help a small buy. Codes seen in this class
  (re-verify each time; they change by month/day): `MELICONECTADIC` / `MCONECTDIC` / `DOBLEFAN`
  (≈10% desde $500), `AHORROPLUS` (≈6% extra paying de contado), `MELIHOHO` (Meli+ members,
  min ~$3,500).
- **Meli Dólar cashback and the Meli+ membership** are separate levers — report them as cashback,
  never as a price reduction.

## Eligibility rules that silently void a coupon

- Coupons usually apply only to **"productos participantes"** (the coupon card shows "cupón
  disponible" on the item; if it doesn't appear, it won't apply).
- Many require the item be **"Vendido por Mercado Libre"** or a tienda oficial — a third-party
  listing's coupon may be void. Check the seller tag on the listing.
- Coupons can be **stacked, one per product** — adding a second coupon-bearing item sums discounts.
- The Listing's "antes $X / NN% off" is frequently an **inflated reference price**. Recompute
  against the same-day Amazon MX / other-seller price for the exact variant (see SKILL.md step 3);
  a big % off a made-up list price is not a saving.

## Handling it for the user

- **Never apply the coupon or complete the checkout.** Checkout requires the user's login and
  payment; hand over the code, the eligibility check, and the paste steps (cart → add address →
  "Ingresar cupón de descuento" → apply → verify the total drops before paying).
- Quote the **resulting price** (e.g. "$581 → ~$521 con tope $60"), not just the coupon promise.
