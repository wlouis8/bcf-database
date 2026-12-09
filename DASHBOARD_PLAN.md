# BCF Dashboard — Execution Plan

Plan for a single-page HTML dashboard presenting `bcf_income_hwb.csv` and
`bcf_expenditure_hwb.csv`, styled with the Better Care Fund branding palette,
including population-based per-capita figures and an interactive choropleth map.
**Status: built 2026-07-07; extended to 2026-27 with mid-2025 populations 2026-12-09 — `dashboard/index.html` (rebuild with
`python3 dashboard/build_data.py`). Final palette (validated):
categorical `#913f83 #52933b #3b5eb2 #49bbda #48a77e #448fcd #a8b540 #026f99`,
sequential map ramp `#afd4ea → #00435e` (6 quantile classes).**

## 1. Deliverable & tech approach

- **`dashboard/index.html`** — one fully self-contained file (inline CSS, inline JS,
  embedded data + map geometry). Opens by double-clicking; no server, no CDN, works
  offline.
- **`dashboard/build_data.py`** — prep script that reads the two CSVs plus the cached
  population and boundary files, cleans and pre-aggregates, and injects a compact
  JSON payload into the HTML template (re-run whenever the CSVs are rebuilt).
- **`raw/population/`**, **`raw/geo/`** — downloaded-once caches of the ONS inputs
  (population estimates, boundary GeoJSON), kept unmodified like the BCF workbooks.
- Charts: hand-rolled inline SVG (bar / stacked bar / line / choropleth) rather than
  a charting library — keeps the file small, gives full control over BCF colours,
  avoids CDN dependencies. Load the `/dataviz` skill at build time before writing
  any chart code.

### Data payload strategy (raw CSVs ~6 MB; target ≤ ~2 MB embedded)

- Dictionary-encode repeated strings (years, HWB names, regions, categories) into
  lookup arrays; store rows as integer-index tuples.
- Round `amount_gbp` to nearest £1,000 (display in £m with 1 dp).
- Drop `source_publication` from the payload (static source table in "About the
  data" instead).
- Pre-compute national and regional aggregates in Python so the JS only aggregates
  at HWB level.
- **Population table**: 157 HWBs × 11 years of integers — negligible size; embed in
  full so every view can compute per-capita client-side.
- **Map geometry**: simplified England-only boundaries, quantised integer
  coordinates (TopoJSON-style), ~150–300 KB embedded.

## 2. Data cleaning (in `build_data.py`, not in the source CSVs)

- **Normalise category name variants** in expenditure `category`:
  `iBCF` → `Improved Better Care Fund`, `DFG` → `Disabled Facilities Grant`,
  `Minimum NHS Contribution`/`NHS Minimum Contribution` → `NHS minimum contribution`,
  `Care Act Implementation Related Duties` → `…related duties`, the two long/short
  "Bed based intermediate Care Services" labels → one label, etc.
- **Junk categories**: fold `<Please Select>`, blank, `Shropshire Council`, `NHS`,
  `CCG`, `Community`, `Community Care`, `Multiple Support services…` into
  `Not specified` (tiny row counts).
- **Blank region** rows (26 income / 94 expenditure — the legacy combined
  Bournemouth & Poole HWB): assign `South West`.
- **Plan vs actual**: keep `measure` on every record; default all views to `plan`,
  with actuals shown only in the dedicated plan-vs-actual view (actuals exist only
  2020-21→2022-23 and only for some components).

## 3. Population & per-capita figures

### Source

ONS mid-year population estimates (MYE), total persons, at upper-tier local
authority level — HWB footprints are upper-tier authorities, so codes match
`hwb_code` directly. Latest release: **mid-2024 estimates, published 30 July 2025**
(includes revised mid-2022 and mid-2023). Fetch the full 2015→2024 back-series via
the Nomis API (population-estimates dataset, all-ages totals) in one call and cache
as CSV in `raw/population/`; Nomis also serves **legacy codes** (Northamptonshire
E10000021, Cumbria E10000006, Bournemouth E06000028, Poole E06000029, Dorset county
E10000009) with estimates up to their abolition, which we need for pre-reorganisation
years.

### Financial-year matching

Financial year `YYYY-(YY+1)` uses the **mid-YYYY** estimate (e.g. 2019-20 →
mid-2019). For 2025-26, reuse mid-2024 (latest available) and footnote it.

### Geography alignment (per-capita must use the footprint as it existed that year)

| HWB rows | Population used |
|---|---|
| Northamptonshire ≤ 2020-21 | E10000021 legacy series |
| Cumbria ≤ 2022-23 | E10000006 legacy series |
| Bournemouth & Poole (blank code, ≤ 2018-19) | Bournemouth + Poole UA sum |
| Dorset ≤ 2018-19 (county footprint, carries E06000059) | Dorset county E10000009 series (year-conditional mapping) |
| Everything else | Current-code series |

### Presentation

- Per-capita = amount ÷ population, displayed as **£ per head** (0 dp).
- A global **£ total / £ per head** toggle on: regional comparisons, HWB explorer,
  HWB rankings, and the choropleth. National overview keeps £bn totals but adds an
  England £-per-head KPI tile.
- Validation: England-total per-head sanity check (e.g. 2024-25: £11.4bn ÷ ~57.7m
  ≈ £198/head) printed by the build script.

## 4. Interactive choropleth map

### Geometry

- Source: ONS Open Geography Portal, **Counties and Unitary Authorities
  (December 2024) Boundaries UK BUC** (ultra-generalised 500 m, clipped) GeoJSON;
  cache in `raw/geo/`.
- Build step filters to England (~153 polygons), keeps EPSG:27700 planar
  coordinates (no projection library needed — linear scale straight to SVG
  viewport), simplifies further if needed and quantises to integers. Target
  ≤ ~300 KB embedded.
- Inset boxes for London (too small at national scale) — a magnified London panel
  beside the main map, standard for English LA choropleths.

### Geography bridge for pre-reorganisation years

2024 polygons are keyed by current codes. For years where BCF data sits on a legacy
footprint, successor polygons inherit the legacy HWB's figure:

- **Per-head metrics inherit directly** (comparable across the merge/split).
- **Absolute £ shows the combined-footprint figure** on each successor polygon with
  a tooltip flag ("pre-reorganisation figure for the combined area").
- Bournemouth & Poole / Dorset pre-2019: BCP polygon shows the B&P figure, Dorset
  polygon the county-footprint figure, tooltip notes Christchurch moved footprints.

### Interactivity

- **Controls**: year slider (2015-16→2025-26), metric picker (total income, total
  expenditure, income by funding source), £ total / £ per head toggle.
- **Hover**: tooltip with HWB name, region, £m, £ per head, rank of 157.
- **Click**: selects the HWB and jumps to the HWB explorer tab pre-filtered.
- **Colour**: sequential ramp from near-white teal tint → BCF dark teal `#1C5A78`,
  5–7 quantile classes with a legend; HWBs with no data for the selected
  year × metric in neutral grey (e.g. most income sources in 2016-17, everything
  except totals in 2020-21). Validate the ramp with the dataviz palette checker.

## 5. BCF branding — colour scheme

Sample exact hex values from the supplied logo image at build time; working
approximations:

| Role | Colour |
|---|---|
| Headings / wordmark teal | `#2A7A8C` |
| Rule / divider teal | `#3D8FA3` |
| Categorical 1 — purple | `#8E3A80` |
| Categorical 2 — royal blue | `#3E5EA9` |
| Categorical 3 — mid blue | `#4E8FC7` |
| Categorical 4 — light blue | `#7FC4D9` |
| Categorical 5 — sea green | `#57A883` |
| Categorical 6 — green | `#6ABF4B` |
| Categorical 7 — light green | `#A4CE5E` |
| Categorical 8 — dark teal | `#1C5A78` |

- The 8-colour logo strip maps naturally to the 8–9 income funding sources and the
  7 areas of spend; assign each funding source / area a **fixed** colour used
  consistently across every chart.
- Choropleth sequential ramp derived from the dark teal; neutral greys for
  axes/gridlines; white cards on a very light teal-tinted background. Header
  reproduces the logo motif (wordmark + thin rule + coloured squares) in CSS.
- Validate text/background contrast (WCAG AA) — lighten/darken samples as needed.

## 6. Dashboard structure (tabbed single page)

**Header**: BCF-branded masthead, year-range subtitle (2015-16 → 2025-26).

1. **Overview (national)**
   - KPI tiles: latest-year total planned income, total planned expenditure,
     England £ per head, number of HWBs, largest funding source.
   - Total BCF planned expenditure by year, 2015-16→2025-26 (from
     `breakdown='total'` — the only slice covering all 11 years; annotate the
     2020-21 COVID collection gap and validated national totals).
   - Income by funding source by year (stacked bar, fixed source colours).

2. **Income**
   - Stacked composition + 100% share toggle by funding source over time.
   - Region comparison for a selected year (£ total / £ per head toggle).
   - Funding-source availability strip (which sources exist in which years —
     prevents misreading discontinuities as real change).

3. **Expenditure**
   - Breakdown picker: `area_of_spend` / `scheme_type` / `funding_source` — with a
     prominent note that these are **alternative slices of the same spend, never
     summed together** (enforced in code: one breakdown at a time).
   - Area of spend over time (stacked, 2018-19→2025-26).
   - Scheme type for a selected year (horizontal bar, top-N + Other; note the
     2025-26 taxonomy change).
   - NHS-minimum national conditions view (`nhs_minimum_spend`).

4. **Map** — the interactive choropleth (§4), with year slider, metric picker and
   per-head toggle; click-through to the HWB explorer.

5. **HWB explorer**
   - Searchable dropdown of 157 HWBs (grouped by region); also reachable by map
     click.
   - Per-HWB: income & expenditure time series (£ and £/head), latest-year
     composition, rank within region and England, population line, and
     plan-vs-actual comparison where actuals exist.
   - LGR footnotes surfaced automatically for affected HWBs (Northamptonshire,
     Cumbria, Bournemouth & Poole, Dorset).

6. **Data & caveats**
   - Sortable/filterable table (year, HWB, region, category, £, £/head) with CSV
     export of the filtered view.
   - Caveat notes from README.md: 2016-17 income = NHS minimum only; 2020-21 gap
     and incomplete actuals; one-source-per-year rule; LGR changes; Winter
     Pressures inside iBCF from 2020-21; population vintage (mid-2024 reused for
     2025-26).

## 7. Interactions

Tabs, year slider/selector, region filter, breakdown picker, plan/actual toggle,
global £ total / £ per head toggle, hover tooltips (£m + % share + £/head), fixed
legend order matching colour assignments. All client-side, vanilla JS.

## 8. Build sequence

1. Sample exact brand hex codes from the logo; define CSS custom properties;
   derive and validate the sequential map ramp.
2. Download & cache inputs: Nomis population back-series (current + legacy codes)
   → `raw/population/`; ONS CTYUA Dec-2024 BUC GeoJSON → `raw/geo/`.
3. Write `build_data.py`: load, clean (§2), build the population table with the
   geography bridge (§3), aggregate BCF data, simplify/quantise geometry (§4),
   emit compact JSON. Print validation checks: national totals match README's
   published figures; breakdowns sum to `total` ±0.1%/year; every HWB×year row
   has a population match; England per-head sanity figure.
4. Static HTML/CSS shell: masthead, tabs, cards, typography.
5. SVG chart helpers (bar, stacked bar, line, tooltip), then views in order:
   Overview → Income → Expenditure → Map → HWB explorer → Data table.
6. Wire filters/state, map↔explorer navigation, empty-state handling for
   year×breakdown gaps.
7. Verify in browser (Preview tools): totals against README validation figures;
   spot-check one HWB (e.g. Barnsley) against the CSVs, including its £/head
   against a hand calculation; check a legacy-geography year on the map
   (Cumbria 2019-20, Northamptonshire 2020-21); tab/filter behaviour; standalone
   `file://` open; responsive down to ~1024 px.

## 9. Out of scope (this iteration)

Inflation adjustment (real-terms £), age-weighted or need-weighted per-capita
denominators (e.g. 65+ population — natural follow-on, the Nomis pull can fetch it),
and any server-side component.
