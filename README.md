# Better Care Fund (BCF) planning data — HWB-level database

Two tidy CSV tables built from every NHS England Better Care Fund planning data
publication, at Health and Wellbeing Board (HWB) level, covering **2015-16 to 2026-27**.

Built 2026-07-07 by `etl/build.py`; 2026-27 added 2026-12-09. Run from this directory with a Python that has
pandas, openpyxl and pyxlsb (the 2026-27 file is binary `.xlsb`; e.g. Anaconda + `pip install pyxlsb`): `PYTHONPATH=etl /opt/anaconda3/bin/python3 etl/build.py`.
Source Excel files are kept unmodified in `raw/`.

## Dashboard

**Live: https://wlouis8.github.io/bcf-database/dashboard/** (served by GitHub Pages from `main`).

`dashboard/index.html` is a self-contained HTML dashboard over the two CSVs
(open it directly in a browser — no server needed): national overview, income,
expenditure, an interactive choropleth map with £-per-head figures, a per-HWB
explorer, and a filterable data table. Rebuild after changing the CSVs with
`python3 dashboard/build_data.py` (it injects the data into
`dashboard/template.html` and prints validation checks). Extra cached inputs it
uses: ONS mid-year population estimates in `raw/population/` (Nomis
current-boundary series `mye_utla_2023bounds_2015-2025.csv`, mid-2025 release of 29 July 2026,
which also revised mid-2022 to mid-2024; the older 2015-2024 file is kept for provenance but no longer read; plus the archived 2001-2018 detailed time series for
pre-2019 Bournemouth/Poole/Dorset footprints) and ONS Dec-2024 Counties &
Unitary Authorities boundaries in `raw/geo/`. See `DASHBOARD_PLAN.md` for the
design decisions (palette validation, legacy-geography bridging).

## Repository contents and licence

- `etl/` — builds the two CSVs from `raw/`; `dashboard/` — builds `dashboard/index.html`.
- `raw/` — unmodified source files. Of the archived ONS "detailed time series 2001-2018"
  only `MYEB1_detailed_population_estimates_series_UK_(2018).csv` is committed (the only
  file the dashboard reads); the full zip is available from ONS.
- Source data: NHS England BCF planning data and ONS population estimates / boundaries,
  © Crown copyright, used under the
  [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

## Source publications

| File in `raw/` | Publication | URL |
|---|---|---|
| bcf_2017-19.xlsx | BCF 2017/19 planning data | https://www.england.nhs.uk/publication/better-care-fund-2017-19-planning-data/ |
| bcf_2018-19.xlsx | BCF 2018/19 planning data (refresh) | https://www.england.nhs.uk/publication/better-care-fund-2018-19-planning-data/ |
| bcf_2019-20.xlsx | BCF 2019/20 planning data | https://www.england.nhs.uk/publication/better-care-fund-2019-20-planning-data/ |
| bcf_2021-22.xlsx | BCF 2021-22 planning data | https://www.england.nhs.uk/publication/better-care-fund-2021-22-planning-data/ |
| bcf_2022-23.xlsx | BCF 2022-23 planning data | https://www.england.nhs.uk/publication/better-care-fund-2022-23-planning-data/ |
| bcf_2023-25.xlsx | BCF 2023 to 2025 planning data | https://www.england.nhs.uk/publication/better-care-fund-2023-to-2025-planning-data/ |
| bcf_2025-26.xlsx | BCF 2025-26 planning data | https://www.england.nhs.uk/publication/better-care-fund-2025-26-planning-data/ |
| bcf_2026-27.xlsb | BCF 2026-27 planning data (Aug 2026) | https://www.england.nhs.uk/publication/better-care-fund-2026-27-planning-data/ |

No planning data publication exists for 2014-15/2015-16 (plans were narrative PDFs), for
2016-17 (only a limited dataset inside the 2017-19 file), or for 2020-21 (plan collection
was suspended during COVID-19; DHSC policy statement confirmed no formal plans were
submitted). Those years are partially covered via later publications — see below.

Each year's figures are taken from **that year's own publication**; later publications are
used only for years that have no dedicated one (2015-16, 2016-17, 2020-21) and for
year-end **actuals** (which only appear retrospectively). The scheme-level detail in the
2022-23 and 2023-25 workbooks also contains re-stated history for 2019-20 and 2021-22;
this is deliberately *not* used, to keep one source per year.

## bcf_income_hwb.csv (9,316 rows)

One row per `year × HWB × funding_source × measure`.

| column | notes |
|---|---|
| year | Financial year, `2016-17` … `2026-27` |
| hwb_code | ONS code of the HWB's upper-tier authority (E06/E08/E09/E10…) |
| hwb_name | As published |
| region | NHS England region (current 7-region names) |
| funding_source | Standardised, see below |
| measure | `plan` or `actual` (year-end outturn, only for additional contributions / Discharge Fund, 2020-21 to 2022-23) |
| amount_gbp | £ |
| source_publication | File the value came from |

Funding sources by year (all standardised names):

- **Disabled Facilities Grant** — 2017-18 onwards
- **NHS minimum contribution** (CCG/ICB minimum) — all years incl. 2016-17
- **Improved Better Care Fund (iBCF)** — 2017-18 to 2024-25
- **Winter Pressures Grant** — separate source in 2019-20 only; from 2020-21 it is
  *included inside the iBCF figure* (the memo column in the source files is excluded here
  to avoid double counting)
- **Additional LA contribution / Additional NHS contribution** — all years from 2017-18
- **Discharge Fund (LA) / Discharge Fund (ICB)** — 2023-24 and 2024-25
- **Local Authority Better Care Grant** — 2025-26 onwards (consolidated iBCF + LA discharge grant)

2016-17 caveat: the 2017-19 workbook column is labelled "Total BCF Funding 2016/17" but
was verified to be the **CCG minimum contribution only** (per-HWB ratio to the 2017-18 CCG
minimum equals the published 1.79% uplift for all 149 HWBs; England sum £3.53bn matches
the 2016-17 CCG minimum, not the £5.9bn total fund). It is therefore stored as
`NHS minimum contribution`. No other 2016-17 income components were published at HWB level.

## bcf_expenditure_hwb.csv (35,386 rows)

One row per `year × HWB × breakdown × category × measure`. **Filter to a single
`breakdown` before summing** — the breakdowns are alternative slices of the same spend:

- `total` — total planned expenditure (every year 2015-16 to 2026-27; the only breakdown
  available for 2015-16, 2016-17 (see caveat) and 2020-21, from the "Historic Planned
  Spend" sheet of the 2025-26 file)
- `scheme_type` — spend by scheme/service type (2019-20 onwards; 2025-26 uses the new
  "activity type" taxonomy, also used in 2026-27; taxonomies evolve between years)
- `area_of_spend` — Acute / Mental Health / Community Health / Continuing Care / Primary
  Care / Social Care / Other (2018-19 to 2025-26; the 2026-27 publication has no area of
  spend field)
- `funding_source` — expenditure by BCF funding source (2019-20 onwards)
- `nhs_minimum_spend` — national-condition measures: mandated and planned NHS-commissioned
  out-of-hospital spend and adult social care spend from the NHS minimum contribution,
  plus the 2016-19 era non-acute NHS-minimum spend splits

For 2022-23, 2023-25, 2025-26 and 2026-27 the publications provide scheme-level rows; these were
aggregated to HWB level for each breakdown. `measure='actual'` rows (year-end total
expenditure, 2020-21 to 2022-23) come from the 2023-25 workbook; the 2020-21 actuals
appear incomplete in the source and should be used with caution.

## Local government reorganisation caveats

- **Bournemouth & Poole** appears as a combined legacy row (2015-16 to 2018-19) with no
  single ONS code (blank `hwb_code`); Bournemouth, Christchurch and Poole starts 2019-20.
- **Northamptonshire** (E10000021) runs to 2020-21; North / West Northamptonshire begin
  2021-22 (income) — they submitted a combined plan in some collections.
- **Cumbria** (E10000006) runs to 2022-23; Cumberland and Westmorland & Furness begin 2023-24.
- **Dorset** rows before 2019-20 relate to the former county council footprint but carry
  the current E06000059 code.

## Validation performed

National totals by year match published figures: £7.28bn (2017-18), £7.69bn (2018-19),
£9.21bn (2019-20), £9.93bn (2021-22), £10.04bn (2022-23), £10.9bn (2023-24), £11.4bn
(2024-25), £11.49bn (2025-26), £10.78bn (2026-27). Within each year, the `scheme_type`, `area_of_spend` and
`funding_source` breakdowns sum to the same total (±0.1%). No duplicate keys.

2026-27 notes: the publication's 2026-27 total (£10.78bn) is below 2025-26 (£11.49bn),
mainly lower DFG (£0.72bn vs £0.95bn) and additional LA/NHS contributions (£1.63bn vs
£2.29bn); the NHS minimum rose to £5.79bn. Planned income equals total planned
expenditure for every HWB. The 2026-27 workbook's Historic Planned Spend sheet restates
earlier years; it is not used (one source per year).
