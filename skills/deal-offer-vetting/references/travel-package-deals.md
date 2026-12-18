# Travel Package Deals — sources, seasons, origins

Reference for vetting/sourcing Mexican beach packages (vuelo + hotel). Pairs with the
"Travel & Vacation Package Deals" section of SKILL.md.

## Where package prices actually live

Agencies that publish priced, per-date catalogs (indexable, extract-friendly):

- **Travel Ticket** (`travelticket.mx/<destino>`) — per-departure-date price table, todo incluido,
  vuelos desde CDMX/MTY/GDL/Toluca/AIFA. Good for "what does date X cost" in the Caribbean.
- **Mundo Joven** (`mundojoven.com/playas-nacionales`) — 4d/3n desde CDMX across many beaches.
- **mexicotours.com.mx** — vuelo + hotel per destino, ranges per noches.
- **tuproximoviaje.mx** (TPVMX) — todo incluido 4d/3n with explicit "ventanas de fechas".
- **travelviajes.com.mx** and `travelviajesmorelia.com` — comparador, prices per person, CDMX + Morelia.
- **mx.tviajes.com** (Travel Viajes) — agregador de mayorista; every card links to a detail page
  with "Descripción del Producto" + "Incluye / No Incluye". Use that page, not the card tags.
- **Agency promos:** Dreamers Lab Travel, OMDI Travel (bloqueos de hotel con fecha), Intertur.
- **Aerolínea/OTA:** Aeroméxico Vacations (promo base vuelo + 2 noches), Viva/Volaris paquetes
  (`yavas.com`). Real but base fares — not full packages.
- **OTAs:** Despegar / Best Day. Useful, but serve a bot wall to the automated browser — pull
  their prices from search snippets and label them as such.

## Seasonality (invierno)

- **Año Nuevo (1–3 enero) es pico** — de lo más caro del año. Lo barato de enero arranca el 4.
- **Última semana de enero:** lo más barato del invierno en el Caribe.
- **Febrero sube:** puente del primer lunes, Carnaval y San Valentín.
- Verano/julio es alta en el Pacífico (Vallarta, Cabos, Mazatlán).

## Origins

- **CDMX (MEX/AIFA/Toluca):** máxima oferta de vuelos y de catálogos.
- **Morelia (MLM):** vuelos **directos Volaris** a Cancún (~2h25), Puerto Vallarta (~1h) e
  Ixtapa/Zihuatanejo (~45 min). **Los Cabos NO tiene directo** → con escala vía CDMX o Monterrey.
  Agencias locales: **Fénix Traveler** (bloqueos con fecha confirmada, tarifa por persona en doble,
  a veces solo hotel sin vuelo), **Mrturista**.

## Pitfalls

- **Card tag vs product description.** Aggregators auto-tag a card (e.g. "Todo incluido" because the
  hotel is all-inclusive) while the fare sold on the detail page is "Solo alojamiento". Always open
  the detail page and quote the régimen from "Descripción del Producto".
- **"Por persona" ≠ total.** Double these numbers for 2 travellers and add the exclusions
  (impuestos locales, traslados, equipaje, resort fees) before comparing.
- **Multi-day blocks ("4 días") often mean 3 noches alojamiento + vuelo** — read the noches field.
- Cross-check the same hotel across origins: an identical hotel can be cheaper from CDMX than from a
  secondary origin because of flight frequency.
