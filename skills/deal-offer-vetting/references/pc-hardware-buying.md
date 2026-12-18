# Used PC & Computer-Hardware Vetting (MX)

Companion to the "Used PC & Computer-Hardware Vetting" section of SKILL.md. Prices move fast —
re-check on the day; the ranges below are calibration anchors, not quotes.

## Where to price (Mexico)

- **New parts:** Amazon MX (search `<part> precio México`), MercadoLibre, and armador catalogs
  (Dimercom, pcgamerbarata, Invictus, pcgamermexico) for full-build totals.
- **Used parts:** MercadoLibre sold/listed listings; Facebook Marketplace for the user's own area.
- **Used Macs:** Back Market and Macfax (macfax.com/value/) give a US resale band you can convert
  to MXN; older M1 minis sit ~$280–450 USD for 8 GB/256 GB.
- Convert at a current rate and label the conversion ("$6,400 MXN ≈ $340 USD").

## Used-part pre-purchase checklist

Ask for these BEFORE travelling to pay:

- **Purchase date / receipt.** Rules out ex-mining on power-sipping cards (RX 6600, RTX 3060);
  "2 semanas de uso" from a stranger is unverifiable, so treat it as a claim, not a fact.
- **GPU-Z screenshot** for any GPU — confirms real chip, VRAM size and codename. Cloned/fake GPUs
  are common on Marketplace; an unknown card that benchmarks far below spec is the tell.
- **MDM / activation-lock status** for used Macs — an enrolled (corporate) Mac mini is a brick; ask
  the seller to show System Settings › General › Device Management is empty.
- **PCIe link** — a x8 card (RX 6600, RTX 5060-class) on a PCIe 3.0 platform loses a few %; harmless
  for a light target, worth naming.
- **Test before paying:** run a game or a stress tool, watch temps and artefacts. Public meetup, cash
  on collection.

## Spec floors by target (DBD-class examples)

- **Dead by Daylight, 1440p 60 fps:** ~RTX 3050 / RX 6600 tier is already overkill (100+ fps). Any
  Ryzen 5 / i5 and 16 GB RAM. Do NOT let the user buy a 9060 XT / RTX 5060 for this — it is ~4× the
  need.
- **A ~$12–16k MXN tower** (Ryzen 5 5500/5600 + A520/B550 + 16 GB DDR4 + RX 6600 used + 500 GB–1 TB
  NVMe + 600 W + mATX case) covers light 1080p–1440p gaming. Monitor is separate (~$2,800+ for 1440p).
- **Platform traps:** Ryzen 5 5500 and 5700G are PCIe 3.0-only, no iGPU — pair with a cheap A520/B450,
  no need for B550. The 5500 has 16 MB L3 vs 32 MB on the 5600; irrelevant for a GPU-light target.

## Socket ↔ RAM generation (one platform per build)

RAM generation is welded to the socket — a mixed bundle cannot work:

| Socket / chipset | CPU family | RAM | Cheap-board picks |
|---|---|---|---|
| AM4 (B450 / A520 / B550 / X570) | Ryzen 3000 / 5000 | **DDR4 only** | A520/B450 for a 5500-class CPU |
| AM5 (A620 / B650 / X670) | Ryzen 7000 / 8000 / 9000 | **DDR5 only** | A620/B650 for a 7600-class CPU |

A B550-F-class board (e.g. ASUS ROG STRIX B550-F GAMING WIFI II) is AM4 + DDR4 + 2× M.2, so it is
the right home for a cheap DDR4 kit; a B650M DS3H is AM5 + DDR5 and will not take it. When a seller
offers a board AND memory in one chat, verify the pair before quoting — the two-platform mistake
(DDR4 stick + B650 board) is common and is the whole verdict. A B550 with BIOS FlashBack updates to
Ryzen 5000 without a CPU installed.

## RAM kit vetting (decode the label before pricing)

A RAM listing's real value lives in three numbers the part number already encodes — capacity, speed
and CAS latency. Decode it instead of trusting the title.

- **Kingston Fury `KF432C16BB/8`** — `KF`=Fury, `432`=DDR4-3200, `C16`=CL16, `BB`=Beast Black,
  `/8`=**8 GB per module** (a `/16` would be one 16 GB stick). Two of these make a 2×8 kit.
- **TeamGroup `TPD416G3200HC22BK`** — `16G`=16 GB (single stick), `3200`=DDR4-3200, `HC22`=CL22.
- **Prefer a matched 2×8 kit over a single 1×16 for the same 16 GB.** Two sticks run dual-channel
  (~5–10% in games) and leave two of four DIMMs free to add another pair later.
- **Effective latency = CL ÷ speed × 2000 ns.** 3200 CL16 ≈ 3600 CL18 ≈ 10 ns, so a 3600 CL18 kit is
  NOT faster than a 3200 CL16 kit — never pay a premium for the larger sticker number.
- When a seller offers both a cheap 3200 CL16 2×8 and a pricier 3600 kit, they are the same real
  performance: take the cheaper one and put the difference into storage.

## AM4 boards with WiFi + Bluetooth (the SKU trap)

Wireless is a SUFFIX on the model, not a given — the same base board ships in radio-less and
radio-equipped SKUs, often at the same price. A box photo showing the plain name is the no-radio
board even when the listing says "con WiFi"; make the seller name the exact model.

| Base name | No radio (useless for BT headphones) | With WiFi + BT |
|---|---|---|
| ASUS Prime B550M-A | "B550M-A" / "B550M-K" | "B550M-A AC" (WiFi 5 + BT 5.0), "B550M-A WiFi II" (WiFi 6 + BT 5.2) |
| Gigabyte B550M K | "B550M K" | "B550M K WIFI6E" (WiFi 6E + BT 5.3) |
| MSI B550M | "B550M-A Pro" | "B550M PRO-VDH WIFI" (WiFi 5 + BT 4.2), "PRO B550M-P WIFI6E" (WiFi 6E + BT 5.2) |

A no-radio board plus a USB WiFi+BT dongle (~$250–400) usually costs MORE than the cheapest board
that has both integrated — the dongle is a hidden line item, never a saving. For headphones any
BT ≥5.0 is fine (audio rides A2DP); the real caveat is latency, so a 2.4 GHz dongle stays better
for competitive play.

### A520 vs B550 (both AM4, both PCIe 3.0 with a 5500-class CPU)

- **A520** (ASUS Prime A520M-K, Gigabyte A520M K V2): ~$900–1,100 new, **2 DIMM, 1× M.2, no
  WiFi/BT, no CPU-less BIOS flash**. Fine for a 5500 + RX 6600 if you use Ethernet and one stick.
- **B550**: ~$1,700–2,000 new with WiFi, **4 DIMM, 2× M.2, WiFi+BT variants, BIOS FlashBack**. The
  premium buys the second M.2, the RAM headroom and the radio — nothing else a 5500/RX 6600 uses.

Anchor prices (MercadoLibre MX, new, calibration only): A520M-K ~$999; Prime B550M-A AC ~$1,700;
Gigabyte B550M K WIFI6E ~$1,800; MSI PRO B550M-P WIFI6E ~$1,840; MSI B550M PRO-VDH WIFI ~$2,000;
ROG STRIX B550-F GAMING WIFI II ~$2,500 used. When ML serves its bot wall, pull these from
`web_search` with `site:mercadolibre.com.mx <model>` and label them as listing prices.

## Storage sizing for a games drive

- **256 GB is too small for a Windows gaming box** — the OS takes ~40 GB and a modern title 50 GB+,
  so it fills within months. 1 TB is the practical floor for the game drive.
- **A SATA SSD is the cheaper game drive and indistinguishable in-game.** At 1 TB, NVMe carries a
  ~$500–1,000 premium and buys nothing for load times in a title like DBD. If the board has a free
  M.2 slot, use it for tidiness; otherwise SATA is fine — the build already has the board's SATA data
  cable and a free PSU SATA connector.
- Avoid no-name / DRAM-less SSDs: they degrade and die without warning, so a used drive from a known
  brand (Kingston A400, Crucial BX500/MX500, WD Blue SA510) is the safer cheap pick.

## PSU (fuente) vetting

Wattage alone does not qualify a PSU. A 5500 + RX 6600 build draws ~250–300 W under load, so any
500–600 W unit has enough capacity — the risk is quality, not headroom.

- **Check the PCIe connector count first.** An RX 6600 needs one 8-pin (6+2); a two-8-pin card needs
  a unit that has two. A PSU listed as "le falta 1 cable 6+2" cannot feed the GPU — that alone can
  disqualify it.
- **Flag low-tier brands by cert and efficiency, not by the wattage sticker.** Acteck-class units
  ship **no 80 PLUS certification, ~68% efficiency, no active PFC** — they run a light build but are
  the build's weak link, and a failure can take the board or GPU with it. Recommend a 550–650 W 80+
  Bronze from a real brand (EVGA / Cooler Master / Seasonic) as the first upgrade.
- **A case+PSU bundle hides the PSU's value.** Priced together (e.g. ~$900 when the case alone lists
  ~$859) the PSU looks free; judge it on its own spec, not the bundle.

## First-build cable checklist (what the boxes do NOT include)

When the user assembles from mixed sources, name what is missing before they hit it mid-build:

- **AC power cord (C13)** for the PSU — most PSUs omit it; reuse one from an old PC/monitor.
- **DisplayPort cable** for a 5K / high-res monitor — HDMI 2.0 tops out at 4K60, so 5K60 needs DP.
- **Case fan power / RGB hub** — a budget case may not include the controller for its RGB fans, and
  the board has only ~2 chassis-fan headers.
- **CPU cooler** — a tray/OEM Ryzen (no box) does not include the stock Wraith; a boxed one does.
- The board supplies its own SATA cables and M.2 screws; a non-modular PSU has all its cables attached.

## DIY vs prebuilt (2026 RAM-crisis note)

DDR4/DDR5 prices rose 3–5× during 2026, so RAM is now the largest single line item and the DIY
saving over a prebuilt shrank to roughly 10–20% (was 30–40%). Always quote both: hunt a prebuilt
with old locked-in pricing as well, since it can beat DIY on a match-spec basis.

## "Should I buy this to run the agent?"

A Hermes/agent host uses REMOTE model APIs — no local GPU needed. The binding constraint is RAM:
macOS/Windows + Chromium + Docker (Postgres) needs 16 GB to breathe; 8 GB is too tight under load.
If the user's current box already runs everything 24/7, the honest verdict is usually "keep it".
