# Extracting Vendor Plan/Offer Terms

Use when the vendor's official page renders client-side, or when the offer details are baked into card images instead of text. Applies to telco/retail offer pages and any "offer card" UI.

## 1. Text extraction on a JS-rendered page

`web_extract` on such a page often returns only the nav/footer (the plan grid is rendered after load). Use the browser instead:

```python
import time
goto_url("https://vendor.example/plans"); wait_for_load(); time.sleep(5)
print(js("document.body.innerText")[:3000])
```

## 2. The catalog usually lives in image alt text

When `innerText` shows only labels, harvest the images — alt attributes frequently carry the full product catalog including price variants:

```python
js("Array.from(document.querySelectorAll('img')).map(i=>[i.alt, i.currentSrc||i.src])")
# -> ["Recarga Mi Bait $500 Portabilidad móvil", "https://.../sim/app-500-card.webp"]
```

Also list link/button labels to catch tabs and sibling offers you would otherwise miss.

## 3. Read the numbers off the artwork

Offer terms (GB, vigencia, fine print, validity dates) are often ONLY inside the card artwork. Download the candidates and read them with vision:

```bash
cd "$BH_AGENT_WORKSPACE" && curl -sL -o card.webp "<card-url>"
```

Then `vision_analyze` each card and transcribe price, quantity, period, conditions, and validity. Compare the offer variant against the vendor's REGULAR card for the same price — that difference is the honest measure of the deal.

## Why it works

Cards are the vendor's authoritative wording: they carry the period marker ("Cada mes"), the total ("Durante 1 año"), the fine print in a footnote, and the validity window ("Válido del 05 al 18 de noviembre"). The page text and the aggregator summary both omit or flatten these.
