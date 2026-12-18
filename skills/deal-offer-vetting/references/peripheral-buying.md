# Peripheral & Replacement-by-Shape Buying (Mexico)

Companion to the "Peripherals & replacement-by-shape" rules in SKILL.md. Use when the user wants to
replace a mouse, keyboard or headset and frames it as "one like my old X" — the law for these is:
recommend the SHAPE, vet the FEEL, price it in pesos.

## 1. Pin the shape family

Manufacturers reuse one mold across model numbers. Logitech's right-handed ergo body is shared by
G403 (wired) / G603 (AA wireless) / G703 (rechargeable) — all 124 × 68 × 43 mm, same palm-flavored
grip with a rear hump. Search `"<model> successor / equivalent / alternatives"` and
`"<model> vs <sibling>"` to reveal which numbers are the same shell. Record L×W×H, grip type
(palm / claw / fingertip), and hump position before hunting a replacement.

**Record the shape CLASS, not just the size.** Shape databases state it explicitly — `Shape type`
(Symmetrical vs Ergonomic), `Thumb rest` (yes/no), `Hump placement` (center/rear). Budget "gaming
mice" (Redragon M916, Ajazz AJ139, Razer Viper, Logitech G305) are symmetrical with a center hump and
no thumb rest: a different class from a rear-hump right-handed ergonomic body, and no sensor wins make
them fit the user's grip. Say the mismatch plainly instead of recommending by spec.

**Pin the exact variant before pricing.** One name spans SKUs 2–3× apart: a mouse's "V2" can be a
12k-DPI PAW3311 budget unit or a 26k-DPI PAW3395 one; "3" vs "3S"; a plain board name vs an AC/WiFi
suffix. A Marketplace listing's bare model name is ambiguous — make the seller confirm it before you
quote a price or call it a deal.

## 2. Find modern equivalents

- **Shape databases**: EloShapes ("mouse find-similar" → alternatives list), MouseMetric (per-model
  pages carry a "similar to" list and an ideal-hand-size chart). Both surface clones from other brands.
- **Community**: r/MouseReview is where the currently favored clone is named; it also tracks build
  quality, so it is the fastest read on whether a candidate feels cheap.
- Discontinued originals (G703, G604) are resold ABOVE list — the modern clone is the better buy.
  Recommend the clone, not a marked-up unit of the old SKU.

## 3. Vet build FEEL before recommending

A peripheral can win on sensor-per-peso and still miss what the user wants. Read 2–3 independent
reviews looking specifically for: plasticky/cheap coating, creaking or side flex under grip, poor
skates, mushy click feel. Sources that report this in-hand verdict:

- Tom's Guide (its verdict names "cheap plastic" / "low quality materials" as cons).
- Aim-focused YouTube reviewers (e.g. boardzy) — blunt about coating and flex.
- Smaller hardware sites (PCMENA and similar) flag "plasticy build", "mushy clicks".

When comfort/hand-feel is the user's stated goal, consumer sentiment ("it feels like a $50 mouse") is
worth more than the spec sheet. Say plainly when a cheap pick is a comfort downgrade.

## 4. MX price sources (accessories)

- **Amazon MX** — read product pages and search results with `browser_exec`. `web_extract` frequently
  returns empty on Amazon product pages (price is client-side). Search extraction:
  `document.querySelectorAll('div[data-asin][data-component-type="s-search-result"]')`, then read
  `h2` innerText and `.a-price .a-offscreen` per row.
- **MercadoLibre MX** — serves a bot wall to the automated browser; take prices from `web_search`
  snippets and label them as marketplace prices. Escalate with `blocked-page-recovery`.
- **Local retail** (Cyberpuerta, Elektra, Keychron MX, Sigma Tiendas) — use to check whether an
  import brand even has a MX distributor, and its peso price.
- Imported peripherals land at 2–3× their US price in MX. Convert at the day's rate (search
  "tipo de cambio USD MXN hoy"; ~19.7 MXN/USD) and add shipping before quoting the import route.

## 5. Verdict shape

State the tradeoff in pesos, not adjectives: "el barato ahorra ~$450 pero se siente plástico y es
ergonómicamente pobre; el de $1,162 te da el agarre y el feel". Then offer to watch the chosen SKU
(see `product-price-monitor`).

## 6. Facebook Marketplace peripheral listings

- You cannot browse Facebook Marketplace — it requires login. Ask the user for the listing link or a
  screenshot instead of trying to open it.
- The listing photo and the bare model name rarely pin the variant: get the exact SKU, and confirm the
  bundle includes the *wireless receiver (dongle)* and its cable — a 2.4 GHz-only mouse without the
  dongle does not work wirelessly.
- A Marketplace ask is only a deal if it beats the same-day Amazon MX / MercadoLibre price for the
  EXACT variant. Local + new + same price as Amazon is convenience, not savings, and Marketplace
  carries no warranty.

## 7. Repair-instead-of-replace is a soldering job — gate it

When the failing part is a mouse main switch (left click stops registering a hold, or double-clicks),
the fix is a switch SWAP: desolder 3 pins, solder a new switch. Gate the do-it-yourself option on
whether the user already owns a soldering iron — if he'd have to buy the iron + solder sucker +
solder, the tooling costs about as much as a new budget mouse, so recommend the new buy instead. The
screws hide under the feet (Torx T4/T5 plus Phillips PH000); a flathead strips the Torx head and
then it cannot be opened at all, so name the correct bit — Truper precision Torx T4/T5 and PH000
drivers sell loose for ~$20 MXN at any ferretería (some units use security Torx: TS5). Drop-in
switches: Kailh GM 8.0, TTC Gold 80M, Panasonic EVQ-P0E07K (silent) or the matching Panasonic
EVQ-P0D07K. Cleaning is free and comes first: isopropyl alcohol + cotton swabs for the wheel, and a
contact cleaner on the old switch can revive a mildly worn one for weeks before you need the iron.
