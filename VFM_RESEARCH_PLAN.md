# Research plan: Value for money of the Better Care Fund (England)

**Status:** plan (drafted 2026-07-08). Companion to the HWB-level BCF database in this
repo (`bcf_income_hwb.csv`, `bcf_expenditure_hwb.csv`, 2015-16 → 2025-26) and the
dashboard in `dashboard/`.

---

## 1. Motivation and framing

The Better Care Fund is England's longest-running mechanism for pooling NHS and local
government money (mandated under s.75 NHS Act 2006 agreements since April 2015). The
minimum pooled fund has grown from roughly £3.8bn at announcement (June 2013 Spending
Round) to ~£9bn by 2025-26, absorbing along the way the improved BCF grant (from
2017-18), the Winter Pressures Grant (2018-19, 2019-20), the Disabled Facilities Grant,
and the Adult Social Care Discharge Fund (from 2022-23).

Its value for money has been formally questioned — the National Audit Office (2017,
*Health and social care integration*) found the BCF's first year missed its principal
targets (emergency admissions and delayed transfers of care both rose; planned savings
were not achieved) — but there has been **no full-programme VfM assessment covering the
fund's second decade**, and none exploiting spend variation across all ~150 Health and
Wellbeing Boards. That is the gap this project fills, using the panel this repo already
provides.

**Central question:** *Has the Better Care Fund delivered value for money — and under
what conditions, in which places, and for which types of spend does it deliver more or
less of it?*

### VfM framework

Use the NAO **4Es** as the organising structure, mapped onto a programme logic model
(inputs → activities → outputs → outcomes), with HM Treasury **Magenta Book** standards
for the evaluation design and **Green Book** conventions for any monetisation:

| Dimension | Question | Main evidence |
|---|---|---|
| **Economy** | Were inputs obtained and deployed at reasonable cost? Is BCF money additional or relabelled? | Spend composition analysis (WS1) |
| **Efficiency** | What outcome is produced per £? How does cost-per-outcome vary across HWBs? | Unit-cost benchmarking, break-even analysis (WS4) |
| **Effectiveness** | Did the fund's target outcomes improve, and can improvement be attributed to BCF spend? | Outcome panel + econometrics (WS2, WS3) |
| **Equity** | Does spend track need? Did outcome gaps between areas narrow? | Distributional analysis (WS1, WS2) |

A fifth, programme-specific lens: **does pooling itself add value** (better joint
planning, s.75 governance) net of its transaction costs (planning/assurance burden)?
This is qualitative (WS5) and matters because it is the BCF's distinctive mechanism.

---

## 2. Research questions

1. **RQ1 (Economy):** What has the BCF actually funded, 2015-16 → 2025-26? How has the
   composition shifted (social care protection vs discharge vs prevention vs community
   health)? How much is genuinely additional vs relabelled pre-existing spend?
2. **RQ2 (Effectiveness — descriptive):** How did the fund's own target metrics evolve —
   non-elective admissions, delayed transfers of care (to Feb 2020), discharge delays
   (post-2021 sitreps), permanent residential admissions 65+, reablement effectiveness
   (91-day at home), avoidable emergency admissions — nationally and by HWB, against
   both pre-BCF baselines and the trajectories in BCF plans?
3. **RQ3 (Effectiveness — causal):** Is higher BCF spend per head (level, growth, or
   scheme mix) associated with better outcomes, conditional on need? What do the
   cleanest available quasi-experiments (the 2017-18 iBCF injection; the 2022-23
   Discharge Fund) show?
4. **RQ4 (Efficiency):** What is the implied cost per unit of outcome (per admission
   avoided, per delayed day avoided, per residential admission deferred), and how large
   would effects need to be to justify the fund's cost (break-even/NAO-style test)?
5. **RQ5 (Equity):** Does BCF spend per head track need (deprivation, age structure,
   ASC relative needs)? Have outcome inequalities between HWBs narrowed?
6. **RQ6 (Mechanism):** What do local plans, governance documents, and prior
   evaluations say about *how* pooling changes behaviour — and what are the transaction
   costs of the planning/assurance regime?

---

## 3. Evidence review (Workstream 0/1 input)

Systematically collect and position against:

- **Official audit/scrutiny:** NAO 2014 (*Planning for the Better Care Fund*), NAO 2017
  (*Health and social care integration*), Public Accounts Committee reports (2017 and
  any later), NAO 2018 (*The health and social care interface*).
- **Government evaluations and reporting:** DHSC/NHSE annual BCF reports and quarterly
  reporting outputs; the DHSC-commissioned iBCF/Winter Pressures evaluations (PSSRU/LSE
  strand — confirm citations during the review); BCF policy frameworks and planning
  requirements for each cycle (to build the objective/metric timeline).
- **Academic:** panel studies of DTOC and integration (Fernandez, Forder, Marczak,
  Wistow et al.; PIRU's Integrated Care Pioneers evaluation as adjacent evidence),
  literature on pooled budgets and integration effects (the repeated finding that
  integration initiatives rarely reduce admissions — Nuffield Trust / Health Foundation
  syntheses).
- **Think-tank commentary:** King's Fund, Nuffield Trust, Health Foundation, LGA/ADASS
  budget surveys (for the additionality question).

Outputs: an annotated bibliography; a **policy timeline table** (year × objectives ×
metrics × funding streams × planning requirements) — this is load-bearing for every
later workstream because the BCF's objectives changed materially over time and VfM must
be judged against contemporaneous objectives, not today's.

---

## 4. Data

### 4.1 Already in this repo
- `bcf_income_hwb.csv` — year × HWB × funding source × plan/actual, 2015-16 → 2025-26.
- `bcf_expenditure_hwb.csv` — scheme-level planned spend detail (richest from 2022-23,
  where workbooks carry scheme-type breakdowns).
- ONS mid-year populations incl. legacy-boundary bridging (`raw/population/`), Dec-2024
  boundaries (`raw/geo/`), and the HWB↔UTLA code aliases (North Yorkshire, Somerset,
  Buckinghamshire, Dorset) already solved for the dashboard.

### 4.2 To acquire (new `raw/` inputs, extend `etl/`)
| Data | Source | Use |
|---|---|---|
| Delayed transfers of care, monthly by LA, 2010-11 → Feb 2020 | NHS England statistics | Core outcome, with pre-BCF baseline |
| Discharge delay sitreps (from Dec 2021) | NHS England (trust-level — needs trust→LA apportionment; flag as lower quality) | Post-DTOC discharge outcome |
| Non-elective/emergency admissions by LA | NHS Outcomes Framework / OHID Fingertips (HES-derived) | Core outcome |
| Avoidable emergency admissions (ambulatory-care-sensitive) | OHID Fingertips | Core outcome, BCF metric |
| ASCOF 2A (residential admissions 65+ per 100k), 2B (reablement 91-day), by council | NHS Digital ASCOF | Core outcomes, BCF metrics |
| Adult social care finance return (ASC-FR) by council | NHS Digital | Additionality test (RQ1): does BCF crowd out own-spend? |
| LA revenue outturn (RO3 social care) | MHCLG | Cross-check ASC-FR |
| IMD 2015/2019, ASC relative needs formula components | MHCLG / DHSC | Need controls, equity analysis, identification |
| GDP deflators | HM Treasury | Real-terms series |
| PSSRU Unit Costs of Health and Social Care; NHS reference costs | PSSRU / NHSE | Monetisation (WS4) |
| BCF year-end reporting (actuals, metric performance by HWB) | gov.uk publications; FOI to DHSC/NHSE if unpublished | Plan-vs-outturn; local metric performance |

**Design rule:** extend the existing ETL (one new `etl/outcomes.py` module, same
one-source-per-year discipline, validation prints) so the whole evidence base stays
reproducible from `raw/`. Convert everything to a single tidy panel:
`year × hwb_code × variable × value`, on the same HWB geography with the existing
aliases.

### 4.3 Known data limitations to design around
- **Plans ≠ outturn.** The database is mostly *planned* spend; actuals exist only for
  some streams/years. Frame spend results as "planned resource deployment"; pursue
  year-end actuals via publication search + FOI; test plan-vs-actual divergence where
  both exist (2020-21 → 2022-23 additional contributions) to bound the measurement
  error.
- **DTOC series break** (suspended Feb 2020, never restarted) — the single best BCF
  outcome measure dies mid-panel. Handle with a two-era design (2015-2020 / 2021-2025)
  rather than pretending continuity.
- **COVID structural break** — 2020-21 has no plans (already documented in README) and
  outcomes are anomalous 2020-2022. Year fixed effects plus era splits.
- **2016-17 income column mislabel** (already corrected in the pipeline — the 2017-19
  "Total BCF Funding 2016/17" column is actually the CCG minimum; keep this footnoted
  in outputs).

---

## 5. Workstreams and methods

### WS1 — Spend analysis (Economy, Equity of inputs)
Real-terms (deflated) national and per-head series; composition by funding source and
scheme type (harmonise the scheme taxonomy across publication vintages — a genuine
piece of work given the 2022-23+ scheme detail vs earlier aggregates); distribution
across HWBs (per-head range, Gini, spend-vs-IMD gradients); **additionality test**:
regress council own ASC spend on BCF receipts (esp. the iBCF step) — if £1 of iBCF is
associated with ~£1 less own-spend growth, the fund is substituting, which reframes the
whole VfM question. Much of the descriptive layer can extend the existing dashboard.

### WS2 — Outcome panel (Effectiveness, descriptive)
Assemble the outcome panel back to ~2011-12 (pre-BCF baseline matters). National trends
against the fund's contemporaneous objectives; HWB-level small multiples; comparison of
actual metric trajectories against *planned* trajectories where BCF plans specified
them (the 2015-16 plans did — the NAO's admissions finding came from exactly this
comparison; replicate and extend it).

### WS3 — Econometric evaluation (Effectiveness, causal)
The fundamental constraint: BCF is universal — no untreated HWBs — so the estimand is
the **marginal effect of spend intensity/mix**, not a programme-level effect. Be
explicit about this in every output. Design, in increasing order of ambition:

1. **Two-way fixed-effects panel:** outcome per head on BCF spend per head (and scheme
   shares), HWB FE, year FE, need controls; lag structures (0-2 years); cluster by HWB.
2. **Event-study around the iBCF injection (2017-18):** a large, sudden,
   formula-allocated increase paid direct to councils. Exposure = iBCF per head.
   Because allocation followed the ASC relative needs formula, condition on formula
   components; the residual variation (and the sharp timing) does the identification.
   Same template for the 2022-23 Discharge Fund.
3. **Robustness:** placebo outcomes BCF shouldn't move (e.g. elective admissions),
   pre-trend tests, era splits, dropping COVID years, alternative deflators/population
   denominators, spatial spillover checks (neighbouring-HWB spend).
4. **Power analysis up front:** BCF is ~2-3% of total health+care spend in an area;
   plausible effect sizes may be undetectable. Better to state detectable-effect bounds
   honestly than to over-interpret nulls — a precise null against a stated minimum
   detectable effect is itself a VfM finding.

Endogeneity risks to confront in writing: funding follows need (biases spend effects
toward zero or perversity); winter/discharge money chased poor performance (reverse
causality). The formula-conditioning and event-timing designs are the mitigation, not a
cure.

### WS4 — Economic analysis (Efficiency)
Two modes, chosen by what WS3 supports:
- **If credible effects found:** monetise using unit costs (emergency admission ~£2-3k,
  excess bed-day, net annual residential placement cost) → cost-consequence and
  benefit-cost ratios with sensitivity analysis (Green Book conventions).
- **Break-even framing regardless:** "for the £Xbn 2015-2026 to break even, it would
  need to have avoided N admissions / M bed-days per year" — computed transparently,
  compared against observed trends and against the effect-size bounds from WS3. This is
  the NAO-style test and is robust to weak identification.
Plus cross-HWB efficiency benchmarking (cost per outcome by HWB; optional stretch: DEA
frontier), clearly labelled as descriptive.

### WS5 — Qualitative and documentary strand (Mechanism)
Purposive case studies of 4-6 HWBs sampled on the WS1×WS2 matrix (high/low spend per
head × improving/declining outcomes): published BCF plans and narratives, HWB minutes,
local evaluations, s.75 details via FOI if needed. Themes: what pooling changed in
practice, governance/transaction costs, why scheme mixes differ. Optional: interviews
with BCF leads (needs consent process; decide at Phase 0 whether in scope).

### WS6 — Synthesis
A structured VfM judgment per the 4Es table, weighing quantitative and qualitative
strands, with an explicit evidence-strength rating per claim (à la NAO). Deliberately
separate: (a) what the money bought, (b) what happened to outcomes, (c) what can be
attributed, (d) what it implies for the fund's design (e.g. additionality rules, metric
regime, planning burden).

---

## 6. Deliverables

1. **Literature & policy review note** incl. the objective/metric/funding timeline
   table (also useful as a dashboard page).
2. **Extended reproducible database:** outcomes panel + deflators + need indices added
   to this repo, built by the same ETL discipline, with README documentation.
3. **Technical report** (econometrics, full specification and robustness tables).
4. **Final VfM report** — NAO-style, 4Es structure, ~30-40pp with an exec summary.
5. **Dashboard extension** — an "Outcomes & VfM" section (spend-vs-outcome scatters,
   metric trends, break-even calculator) using the existing palette and build pipeline.

## 7. Phasing (~10-12 weeks at part-time intensity; compressible)

| Phase | Weeks | Work |
|---|---|---|
| 0. Scoping | 1 | Logic model, finalise RQs, decide interview scope, power analysis sketch |
| 1. Review + data | 1-3 | Evidence review; acquire and ETL the outcome/need/finance datasets |
| 2. Descriptive | 3-5 | WS1 spend analysis, WS2 outcome panel; interim findings note |
| 3. Econometrics | 5-8 | WS3 designs, robustness |
| 4. Economics | 8-9 | WS4 monetisation / break-even |
| 5. Cases | 9-10 | WS5 documentary case studies (can parallel Phase 3-4) |
| 6. Synthesis | 11-12 | Final report, dashboard extension, replication check |

Gate after Phase 2: if outturn data proves unobtainable and plan-vs-actual divergence
looks large, re-scope WS3 claims accordingly before investing in econometrics.

## 8. Risks and honest limits

- **Attribution ceiling:** no counterfactual England-without-BCF exists; the strongest
  honest claims are about marginal spend effects and break-even bounds. Say so
  prominently — over-claiming is the main quality risk in this literature.
- **Planned-spend basis** of the core database (mitigations in §4.3).
- **Outcome series breaks** (DTOC, COVID) — two-era design.
- **Geography churn** — already solved via the dashboard alias table; reuse it.
- **Scheme taxonomy drift** across publication vintages — budget real time for the
  harmonisation in WS1; document every mapping.
- **FOI dependency** for actuals/metric returns — start requests in week 1 (20 working
  day statutory clock); design so the project succeeds without them.

## 9. Quality assurance

- Pre-specify WS3 primary specifications before estimating (a short analysis plan
  appended to this file), so robustness choices aren't outcome-driven.
- Validation prints for every new ETL module (national totals, duplicate keys), same as
  the existing pipeline.
- Independent re-derivation of headline numbers (spend totals, break-even arithmetic)
  from raw sources before publication.
- Facts recalled from memory in this plan (NAO figures, fund sizes, grant amounts) are
  **to be verified against primary sources in Phase 1** before appearing in any output.
