---
name: deal-offer-vetting
description: "Vet a deal/offer the user sends: official terms, real cost."
version: 0.1.0
author: Cerberus (Hermes Agent)
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Deals, Offers, Purchases, Verification, Consumer]
    related_skills: [product-price-monitor, blocked-page-recovery]
---

# Deal & Offer Vetting

Evaluate a promotional offer, plan, or listing the user is considering — usually delivered as a phone screenshot of a marketplace or deal aggregator plus a short question ("¿cómo ves?"). The deliverable is a verdict grounded in the VENDOR'S OWN terms, with the real total cost decoded and the marketing exaggerated or exposed.

## When to Use

- A screenshot of a promo/listing/plan with "¿cómo ves?", "¿conviene?", "¿lo compro?".
- Comparing a carrier plan, subscription, insurance, or product price before purchase.
- Deciding between two device models at discounted prices (smartwatch, phone, appliance, monitor) —
  see "Device & Gadget Purchase Decisions" below. This includes the case where the right verdict is
  "keep what you have" rather than "buy either".
- Vetting a **used PC or computer part** (whole build, GPU, CPU, used Mac mini) on Facebook
  Marketplace / MercadoLibre — see "Used PC & Computer-Hardware Vetting" below.
- Finding or comparing **travel packages** (vuelo + hotel) across destinations and departure cities,
  or vetting one the user names ("aver ese de 6274", "y en febrero?") — see
  "Travel & Vacation Package Deals" below.
- Any offer whose copy may not mean what it reads like.

Don't use for: recurring price watches with an alert threshold (use `product-price-monitor`), or a plain "what does this cost" lookup (fetch it directly).

## Procedure

### 1. Decode what is actually being sold
Identify the product, the seller (vendor vs reseller vs aggregator), and what the headline price refers to: one-time, per month, or first-month-only. Compute the **total commitment**, not the headline. Done when you can state in one sentence "he pays X now and Y every Z for N periods".

### 2. Verify at the vendor, not at the aggregator
Confirm the product exists on the vendor's own official site and read the vendor's own terms/details for it. Deal aggregators (Promodescuentos and similar) sit behind bot walls and their summaries are marketing; the authoritative terms live at the vendor, so go there first instead of fighting the wall. Done when an official page/product name confirms the offer.

### 3. Recompute the discount against a real reference
Aggregators invent "precio original / precio regular". Compare the offer price to the vendor's own comparable product, and report the gain in that unit-to-unit form ("double data for the same price"), never the aggregator's percentage. Done when the stated discount is either reproduced from a real product or labelled as inflated.

### 4. Benchmark at the same price point
Pull 2-3 direct competitors at the identical monthly spend and quote the comparable metric per 30 days. Done when the user can see whether the offer is best-in-class or just loud.

### 5. Check eligibility, expiry, and fine print
Portability/switch promos require a number currently at another carrier and exclude existing customers; recurring-rate offers often hide a price step after month 1; promo windows close (aggregator listings carry a validity range, and sibling offer cards usually state it). Report the window and the days left. Done when each precondition is stated or explicitly unknown.

## Device & Gadget Purchase Decisions

When the offer is a physical device at a sale price, the deliverable is a decision, not a
description of the hardware. Rules that do the work:

1. **Quote the official price AND the live marketplace price on the same day.** A steep "% off"
   during a national sale event (Buen Fin and similar) is the event, not a find — the same model
   sits near that price across several stores. Verify the event's real closing date before saying
   "buy today" (search it; the dates move every year).
2. **State the decision as a number before you know the user's price.** "≤ $3,800 → buy the newer
   model; ≥ $4,500 → take the older one" turns his next message ("me queda en 3,483") into a
   one-line mechanical verdict instead of a second research round. This is the highest-value move
   in the whole flow.
3. **Compute the premium, then map it to the features he will use in the first year.** A 25-30%
   premium justified by trail-GPS endurance, ski modes or cycling power buys nothing for a gym
   beginner. Say which features are real (safety, years of OS support) and which are brochure.
4. **Benchmark the previous generation and the equal-spend competitor** — the previous model at
   40-50% off is usually the answer for a first purchase that only needs to be worn daily.
5. **Never let an accuracy claim drive the buy.** See `references/device-purchase-decisions.md`:
   no wrist wearable estimates energy expenditure within 20% error, so the fix is calibration
   against ground truth (the scale), not a more expensive sensor.
6. **Name the friction the cheaper device hides**: ecosystem sync gaps on his phone model, what
   must be configured before first use, local warranty vs grey import, and the return window to
   test the sync in. A price that is lower because the device sits outside his ecosystem is not
   the same money.
7. **Close the purchase with preconditions**, not congratulations: configure the profile, run one
   test session, verify the data lands where the pipeline reads it, return it inside the window
   if it does not.

### Monitors & displays

A workstation display is bought for one dominant use, so the usage profile decides and the spec
sheet only informs. The winning-specification monitor can lose the purchase outright.

8. **Compare EFFECTIVE (logical) resolution, not raw pixels.** A 5K 27" running macOS 2× HiDPI shows
   the same content — 2560×1440 logical at ~109 logical PPI — as a 49" DQHD (5120×1440) at 1× (110
   PPI). So "5120×2880 vs 5120×1440" is not a loss of visible lines; it is a loss of *sharpness* per
   glyph. Name the one the user actually loses instead of restating the pixel counts.
9. **macOS has no crisp path below 4K.** A 5120×1440 ultrawide runs non-Retina (soft text) or in a
   non-integer scaled mode (blurrier); only a 2× panel gives Retina text. If a MacBook is his daily
   driver, that alone settles it.
10. **OLED has a text problem and a lifetime problem.** QD-OLED's triangular subpixel layout produces
    colour fringing on small text — worst in light-theme IDEs and terminals, and not fixable by
    calibration. Static IDE chrome, terminal prompts and taskbars are also what burns in. Check that
    the warranty actually covers burn-in before crediting the panel.
11. **Price the workstation change, not just the picture.** Losing one-cable USB-C (video + PD + hub)
    means a charger and a second cable per laptop; a 49" panel is ~1.2 m wide and needs the desk and
    the head-scan to match. Say what the swap does to the dock and the desk.
12. **"Keep what you have" is a valid verdict, and usually the honest one.** A discount on the wrong
    product is not a saving. When the incumbent already fits the dominant use, recommend against the
    swap and state the one condition that would flip it (different priority, space, dark-room use).

### Peripherals & replacement-by-shape (mouse, keyboard, headset)

"Quiero uno como este" means the user wants a SHAPE, not the discontinued SKU. Work in this order:

13. **Identify the exact shape family before searching for a replacement.** Manufacturers reuse one
    mold across model numbers: Logitech's right-handed ergo hump is shared by G403 / G603 / G703
    (same 124 × 68 × 43 mm body). Name the family (L×W×H, grip, hump position), then look for who
    makes that shape today, or you will recommend by spec and miss the fit that was the whole point.
14. **Enumerate modern equivalents from OTHER brands, not just the original's successor.** Shape
    databases (EloShapes, MouseMetric) list "similar to X" clones; r/MouseReview names the current
    favored clone and its build quality. The clone usually beats the marked-up discontinued original —
    say so instead of quoting a resale price on the old model.
15. **Vet the FEEL, not the spec sheet.** On a budget pick, read 2–3 independent reviews specifically
    for build feel — cheap/plasticky coating, creaking/flex, skates, click feel. A peripheral can win
    on sensor-per-peso and still fail the user's real priority; when the user is replacing a device
    they loved for its hand feel, a plasticky cheap winner is the WRONG buy. State that plainly.
16. **Price in pesos same-day, and compute the import route.** Imported peripherals list at 2–3× their
    US price in MX marketplaces (a $44 USD mouse lists ~$1,300 MXN); when the MX price is absurd, quote
    the US/import all-in (rate from a "tipo de cambio USD MXN hoy" search, plus shipping) as the
    alternative. Read Amazon MX with `browser_exec` (see `product-price-monitor`).
17. **"Repair/keep what you have" is a valid verdict.** A failing switch or worn part on an
    otherwise-good device (e.g. a mouse whose left click stops registering a hold) is a repair, not a
    reason to buy — offer the fix as the cheap option alongside the new-buy recommendation.
18. **Classify the shape CLASS before endorsing: symmetrical ≠ ergonomic.** Budget "gaming mice"
    (Redragon M916, Ajazz AJ139, Razer Viper, Logitech G305) are *symmetrical* with a center hump and
    no thumb rest — a different class from a rear-hump right-handed ergonomic body, and no sensor or
    price advantage makes them fit that grip. Read the shape database's explicit fields (`Shape type`,
    `Thumb rest`, `Hump placement`) and name the mismatch plainly when a candidate is the wrong class.
19. **Pin the exact variant before pricing or calling it a deal.** One name spans SKUs 2–3× apart: a
    mouse's "V2" can be a 12k-DPI PAW3311 budget unit or a 26k-DPI PAW3395 one ("3" vs "3S"; a plain
    name vs an AC/WiFi suffix). A Marketplace listing's bare model name is ambiguous — make the seller
    confirm it, and check the ask against the same-day Amazon MX / MercadoLibre price for that EXACT
    variant. "Local, new, same price as Amazon" is convenience, not a discount; a Marketplace unit
    carries no warranty and, for a 2.4 GHz mouse, is useless without its bundled dongle.

See `references/peripheral-buying.md` for shape databases, the shape-class/variant checks, MX
peripheral price sources and the build-feel review list.

## Used PC & Computer-Hardware Vetting

Marketplace listings (Facebook Marketplace, MercadoLibre) for a whole build or a single part — GPU,
CPU, RAM, or a used Mac mini. The deliverable is a verdict on the *part*, priced against the MX
market the same day, plus the pre-purchase checks that decide whether the deal is real.

1. **Marketplace placeholder prices are offer bait, not the price.** "$1" / "$4" on the card is a
   throwaway; the real number sits in the description ("Precio: 1100") or must be haggled. Read the
   description before quoting a price or computing a discount.
2. **Anchor every part in pesos against BOTH new and used ranges, same day.** New: Amazon MX,
   MercadoLibre, Dimercom. Used: MercadoLibre sold listings. Report the used-vs-new gap ("~30% abajo")
   and whether the ask is fair, high, or abusive — never a bare number.
3. **Verify the part, not just the price.** Ex-mining is the default risk on power-sipping cards
   (RX 6600, RTX 3060) — ask purchase date/receipt. Clones/fakes exist (ask for a GPU-Z screenshot:
   correct chip, VRAM, codename). Used Macs: check MDM/business enrollment (an enrolled Mac mini is a
   brick). Always: test running in person, public meetup, pay on collection.
4. **Set the spec floor from the user's own target, then refuse to oversell.** Get the actual goal
   ("DBD 1440p 60 fps") and read the app's own requirements — a 2016 title at 60 Hz is met by an entry
   card (RTX 3050 / RX 6600), so the expensive GPU he is eyeing is ~4× the need. Name what he'd pay
   for that the target never uses.
5. **Match the platform to the part so the motherboard can be cheap.** Quote which CPUs are PCIe
   3.0-only (Ryzen 5 5500, 5700G): they need no B550, an A520/B450 saves ~$500. A x8 card (RX 6600)
   on PCIe 3.0 loses a few % — irrelevant for the target, so say so rather than silently eating it.
   **Match the socket to the RAM generation before pricing any bundle** — AM4 takes DDR4, AM5 (B650)
   takes DDR5 and nothing else, so a DDR4 stick and a B650 board can never go in the same build. A
   Marketplace seller listing several parts routinely quotes them from two platforms at once; check
   that every part lands on ONE platform before you total the build, and when they clash, name the
   mismatch as the answer ("esa RAM no le entra a esa placa") instead of pricing the pile. When the
   board is a budget chipset (A520/B450), state its two gotchas: it may not POST a Ryzen 5000 without
   BIOS ≥2423 and has no CPU-less flash (name the store's 30-day return as the safety net), and it
   ships without WiFi — that needs a B550-with-WiFi, a PCIe card or a USB dongle.
6. **Mind the RAM crisis.** DDR4/DDR5 are up 3–5× on 2026 prices; RAM is now the build's cost driver,
   which narrowed the DIY-vs-prebuilt gap. Recommend 16 GB to start and flag that "32 GB" advice predates the spike. Decode a kit's part number (capacity / speed / CL) before pricing it, and treat 3600 CL18 as equal to 3200 CL16 — see the reference. **Prefer a 2×8 kit over a single 1×16:** one stick runs single-channel and loses ~5–10% in games, so a 1×16 CL22 stick is strictly worse than a 2×8 CL16 kit at a similar price even though both read "16 GB DDR4 3200".
7. **Bundle discount.** When several parts come from one seller, quote the package ask in one message
   ("las dos, ¿$4,300?") and close with the exact message to send.
8. **"Hardware for the agent" is usually a soft no.** A remote-API agent needs no GPU; 8 GB RAM is
   too tight for macOS + Chromium + Docker/Postgres — 16 GB is the floor, and the incumbent box
   already does the job. Give the honest verdict instead of blessing any purchase.
9. **The wireless suffix is part of the model name — read it before pricing.** A base board name
   spans SKUs that differ only by radio: "B550M-A" (no radio) vs "B550M-A AC" (WiFi 5 + BT 5.0);
   "B550M K" (no radio) vs "B550M K WIFI6E" (WiFi 6E + BT 5.3). A seller's box photo showing the
   plain name IS the no-radio board even when the listing says "con WiFi" — make the seller name the
   exact model. Treat WiFi + BT as a spec floor the moment the user names Bluetooth headphones: a
   no-radio board forces a USB WiFi+BT dongle (~$250–400) that erases the cheaper board's saving, so
   the dongle is never a bargain, it is a hidden line item. For headphones any BT ≥5.0 is fine (audio
   rides A2DP); the real caveat is latency, so a 2.4 GHz dongle stays better for competitive play.

See `references/pc-hardware-buying.md` for the MX source list and the used-part checklist.

## Travel & Vacation Package Deals

Beach/holiday packages (vuelo + hotel). Two phases: (a) build a shoppable shortlist across
destinations/origins, then (b) when he names one, verify it and give a decoded verdict. The
shortlist phase is NOT a booking search — agency catalogs are not booking engines.

1. **Search by destination AND by departure city.** The origin changes the price and the routing,
   so re-query with each origin he names (`paquetes <destino> vuelo hotel <mes> <año> desde <ciudad>`).
   Confirm the departure airport actually flies the route before quoting a package from it — see
   `references/travel-package-deals.md` for Morelia's direct routes.
2. **Every "desde $X" is per-person in DOUBLE occupancy, usually a 3–4★ or room-only reference
   tariff.** Never quote it as the trip price: state the per-person/double basis and ask nights +
   travellers before he anchors on it.
3. **The catalog card's tags lie; the product's own description is the truth.** Source the detail
   page ("Descripción del Producto" / "Incluye / No Incluye") and read the régimen literally — an
   aggregator tag said "Todo incluido" on a product whose description said "Solo alojamiento".
   Card tags are auto-generated from the hotel, not from the fare. Report the description, not the tag.
4. **Quote the cheap "desde" and the realistic all-inclusive price side by side.** The lowest number
   usually excludes meals, transfers, taxes, baggage or resort fees; say which. A "$6,274 solo
   alojamiento" is not cheaper than the ~$9,000–10,600 todo incluido once food is added — do that math
   for him instead of letting the headline stand.
5. **Label every price as an unconfirmed reference tariff and name the source.** These are agency
   catalogs, not live quotes; several only confirm the price by WhatsApp quote. When asked "de dónde
   sacas esto", disclose the sources and this caveat plainly — do not present aggregated prices as
   live. OTAs (Despegar/BestDay) serve a bot wall to the automated browser: take their numbers from
   search snippets and label them as such.

See `references/travel-package-deals.md` for the source list, seasonality and origin quirks.

## Report Shape (Spanish, for this user)

Answer in Spanish. Open with the verdict plus the single most important correction — if the copy misleads, the correction IS the answer ("Es oferta oficial, pero no son $500 por el año: son $500 cada mes, $6,000"). Then: what confirmed it, the real total, benchmark bullets at the same price point, and a short "antes de contratar" block with eligibility + expiry + fine-print traps. Include the fine print that contradicts the headline. Close with a question only when real usage changes the verdict (e.g. how many GB he actually burns) — one line, no padding.

Do not ask for confirmation of an obvious interpretation, and do not soften a wrong number: state the arithmetic plainly.

**Delivery: ONE message per turn** — short paragraphs and bullets inside a single message. Do not
split the answer across several chat bubbles, and never send the same block twice (text written on
the same turn as a tool call is already delivered as its own bubble, so re-sending it duplicates
the answer for him). He reads this on a phone: repeated content reads as noise and he says so.

## Pitfalls

- "Durante 1 año" on a prepaid/telco promo means the BENEFIT is locked for 12 months, paid MONTHLY — never a single payment for the year. Multiply out the total before reporting.
- Read the whole offer ladder, not just the item sent: sibling cards state the pricing model explicitly ("$100 Mensuales") and reveal the mechanic that the sent card leaves implicit.
- First-month bait: a "$90 (regular $200)" card whose footnote says "del mes 2 al 12 recarga $200" costs ~$190/mo blended. Report the blended cost, not the headline.
- Don't call a reseller listing a scam before checking the vendor's official site — the offer is usually genuine and the error was in reading the aggregator's copy.
- When a marketplace search page serves a bot wall to the browser session, don't burn calls retrying it: take the price from search-result snippets and the official brand/seller page, and label it as the marketplace price rather than a verified listing. For escalation, `blocked-page-recovery`.
- **A coupon's minimum spend is never a reason to overpay.** A marketplace coupon carries three numbers — compra mínima, tope (max discount), and often app-only + non-stackable-with-other-coupons. Before filling the minimum with items you could buy cheaper elsewhere, compute the break-even: the coupon's discount must exceed the total premium of buying on that marketplace. State it as arithmetic — "el cupón te quita $450, pero sobrepagas $1,800 en RAM y SSD → pierdes $1,350". Fill the minimum only with things that are fairly priced there anyway (a genuine need like a monitor), never by moving a cheap-elsewhere line item onto the marketplace.
- **Mercado Libre coupons rotate daily and most are gated.** General no-bank codes live in ML's own "Cupones" section, renew each morning and sell out; bank codes carry a high compra mínima so they don't help a sub-$1,500 buy. Pull the day's real codes + their mínimos/topes by `curl`-fetching the PromoDescuentos daily post and parsing its embedded JSON (`web_extract` returns only nav on those posts; the browser session is Cloudflare-blocked) — recipe in `references/mx-retail-coupons.md`. Coupons attach to a LISTING, not the site: only items tagged "Ver cupones disponibles" participate, so check the item before promising a code. Decide off the day's LOWEST compra mínima vs the cart total, not the biggest % — a single $581 item is hopeless if every code starts at $700. Quote the resulting price and never complete the checkout for the user.
- **Facebook Marketplace is not browsable by the agent** — its login wall blocks the browser session. Work from the screenshot the user sends; when a field you need (the seller handle, the "tiene problema en…" clause, the real price) is cut off, ask for a fresh screenshot instead of trying to open the listing.
- A vendor "Total a pagar $X" banner next to "durante 1 año" is the amount due for THIS period, not for the year.
- Cap the answer's length: verdict, numbers, conditions, one question. No recounting of the research process.
- Don't recommend the newest model at near-list price: every generation of consumer devices drops
  40-50% within months of launch, so paying list for the newest buys nothing the previous model
  lacks for a first-time user.
- **Aesthetics and availability are legitimate for a habit device.** Colour, case size and looks
  decide whether he actually wears the tracker daily, so a $775 premium over the cheaper model he
  dislikes is defensible — say that out loud instead of treating the cheaper SKU as automatically
  correct.
- **0% installments (MSI) make a higher sticker price financially neutral.** Compare TOTALS
  ("$580 × 6 = $3,480, el mismo total"), state the premium in % and in what it really buys, and
  check the monthly payment against his VARIABLE budget — never against the monthly savings he is
  putting aside for the house.

## Supporting Files

- `references/extracting-vendor-terms.md` — recipe for pulling the real plan terms when the vendor page is JS-rendered or the terms are baked into card artwork.
- `references/device-purchase-decisions.md` — device-buying decision table: accuracy evidence for wearable calorie claims, ecosystem/sync gaps, and the pre-purchase checklist.
- `references/travel-package-deals.md` — source catalog for Mexican beach packages: which agencies publish priced tables, seasonality by month, and per-origin (CDMX / Morelia) routing notes.
- `references/pc-hardware-buying.md` — MX price sources for PC parts, the used-part pre-purchase checklist, and a DBD-class gaming floor.
- `references/peripheral-buying.md` — replacement-by-shape method, shape databases, MX peripheral price sources, and the build-feel review list.
- `references/mx-retail-coupons.md` — Mercado Libre coupon mechanics: where coupons live, the compra-mínima/tope/condiciones anatomy, bank-vs-general codes, eligibility that voids a coupon, and the aggregators to read.

## Verification

- [ ] The product was confirmed on the vendor's official site, not only on the aggregator.
- [ ] The total commitment across the promo period is stated in pesos.
- [ ] Every discount percentage is either recomputed against a real product or labelled inflated.
- [ ] Eligibility, expiry window, and fine print are surfaced.
- [ ] Travel: the product's own detail page was opened; per-person/double basis and régimen came from the description, not the card tag.
- [ ] Answer is in Spanish, verdict first, with no process narration.
