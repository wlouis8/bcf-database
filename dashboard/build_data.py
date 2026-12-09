#!/usr/bin/env python3
"""Build the BCF dashboard data payload and inject it into the HTML template.

Reads (from the project root):
  bcf_income_hwb.csv, bcf_expenditure_hwb.csv
  raw/population/mye_utla_2023bounds_2015-2025.csv          (Nomis MYE, current boundaries)
  raw/population/ukdetailedtimeseries20012018/MYEB1_...csv  (ONS vintage, pre-2019 boundaries)
  raw/geo/ctyua_dec2024_buc_england_27700.json              (ONS CTYUA Dec-2024 BUC, EPSG:27700)

Writes:
  dashboard/data.json                    (debug copy of the payload)
  dashboard/index.html                   (template.html with /*__DATA__*/ replaced)

Run from the project root:  python3 dashboard/build_data.py
"""
import csv
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

YEARS = ["2015-16", "2016-17", "2017-18", "2018-19", "2019-20", "2020-21",
         "2021-22", "2022-23", "2023-24", "2024-25", "2025-26", "2026-27"]
YI = {y: i for i, y in enumerate(YEARS)}

# financial year -> ONS mid-year estimate used (2026-27 reuses mid-2025, latest available)
FY_MID = {y: min(2015 + i, 2025) for i, y in enumerate(YEARS)}

REGIONS = ["East of England", "London", "Midlands", "North East and Yorkshire",
           "North West", "South East", "South West"]

# ── entity canonicalisation ──────────────────────────────────────────────────
# alias code -> canonical code (same footprint, council renamed/re-formed)
CODE_ALIAS = {
    "E10000002": "E06000060",   # Buckinghamshire county -> UA (Apr 2020)
    "E10000023": "E06000065",   # North Yorkshire county -> UA (Apr 2023)
    "E10000027": "E06000066",   # Somerset county -> UA (Apr 2023)
    "E10000009": "E06000059",   # Dorset county -> UA; pre-2019 rows keep county footprint
    "": "X_BP",                 # legacy combined Bournemouth & Poole (no ONS code)
}
REGION_FIX = {"E06000060": "South East", "E06000059": "South West", "X_BP": "South West"}

# local government reorganisation footnotes, keyed by canonical code
LGR_NOTES = {
    "E10000006": "Cumbria HWB ran to 2022-23; Cumberland and Westmorland & Furness took over from 2023-24. Per-head figures use the combined successor population.",
    "E10000021": "Northamptonshire HWB ran to 2020-21; North and West Northamptonshire took over from 2021-22. Per-head figures use the combined successor population.",
    "E06000059": "Rows up to 2018-19 relate to the former Dorset county footprint (including Christchurch); from 2019-20 the current Dorset UA. Populations follow the footprint of each year.",
    "X_BP": "Legacy combined Bournemouth & Poole HWB (2015-16 to 2016-17); Bournemouth, Christchurch and Poole starts 2019-20.",
    "E06000058": "Created April 2019 from Bournemouth, Poole and Christchurch (Christchurch was previously in the Dorset county footprint).",
    "E06000061": "Created April 2021 from the former Northamptonshire county (see Northamptonshire for earlier years).",
    "E06000062": "Created April 2021 from the former Northamptonshire county (see Northamptonshire for earlier years).",
    "E06000063": "Created April 2023 from the former Cumbria county (see Cumbria for earlier years).",
    "E06000064": "Created April 2023 from the former Cumbria county (see Cumbria for earlier years).",
}

# map bridge: canonical legacy entity -> current polygon codes that inherit its
# figure in years where the legacy entity holds the data
MAP_BRIDGE = {
    "E10000006": ["E06000063", "E06000064"],
    "E10000021": ["E06000061", "E06000062"],
    "X_BP": ["E06000058"],
}

# ── category normalisation (expenditure) ─────────────────────────────────────
CAT_FIX = {
    "funding_source": {
        "DFG": "Disabled Facilities Grant",
        "iBCF": "Improved Better Care Fund",
        "Minimum NHS Contribution": "NHS minimum contribution",
        "NHS Minimum Contribution": "NHS minimum contribution",
        "Additional LA Contribution": "Additional LA contribution",
        "Additional NHS Contribution": "Additional NHS contribution",
        "Local Authority Discharge Funding": "Discharge Fund (LA)",
        "ICB Discharge Funding": "Discharge Fund (ICB)",
        "Not specified": "Not specified",
        "<Please Select>": "Not specified",
    },
    "scheme_type": {
        "Care Act Implementation Related Duties": "Care Act Implementation related duties",
        "Bed based intermediate Care Services (Reablement, rehabilitation, wider short-term services supporting recovery)": "Bed based intermediate Care Services",
        "HICM for Managing Transfer of Care": "High Impact Change Model for Managing Transfer of Care",
        "<Please Select>": "Not specified",
    },
    "area_of_spend": {
        "<Please Select>": "Not specified",
        "": "Not specified",
        "NHS": "Not specified",
        "CCG": "Not specified",
        "Shropshire Council": "Not specified",
        "Community Care": "Not specified",
        "Community": "Not specified",
        "Multiple Support services from Primary care, Community Health & social Care": "Not specified",
    },
    "nhs_minimum_spend": {},
    "total": {},
}

INCOME_SOURCES = [
    "NHS minimum contribution", "Disabled Facilities Grant", "Improved Better Care Fund",
    "Additional NHS contribution", "Additional LA contribution", "Winter Pressures Grant",
    "Discharge Fund (ICB)", "Discharge Fund (LA)", "Local Authority Better Care Grant",
]
AREAS = ["Social Care", "Community Health", "Mental Health", "Acute",
         "Primary Care", "Continuing Care", "Other", "Not specified"]

# README-validated national totals (£bn) — these are the planned INCOME totals
README_TOTALS = {"2017-18": 7.28, "2018-19": 7.69, "2019-20": 9.21, "2021-22": 9.93,
                 "2022-23": 10.04, "2023-24": 10.9, "2024-25": 11.4, "2025-26": 11.49, "2026-27": 10.78}


def canon(code):
    return CODE_ALIAS.get(code, code)


# ── load CSVs, building the entity registry ──────────────────────────────────
entities = {}   # canonical code -> {"n": name, "r": region, "last": year_idx}

def register(code, name, region, year):
    e = entities.setdefault(code, {"n": name, "r": region, "last": -1})
    if YI[year] > e["last"]:
        e["last"] = YI[year]
        e["n"] = name
        if region:
            e["r"] = region
    elif not e["r"] and region:
        e["r"] = region


income_rows = []
with open(os.path.join(ROOT, "bcf_income_hwb.csv")) as f:
    for row in csv.DictReader(f):
        code = canon(row["hwb_code"])
        register(code, row["hwb_name"], row["region"], row["year"])
        src = row["funding_source"]
        assert src in INCOME_SOURCES, f"unknown funding source {src!r}"
        income_rows.append((code, YI[row["year"]], INCOME_SOURCES.index(src),
                            0 if row["measure"] == "plan" else 1,
                            round(float(row["amount_gbp"]) / 1000)))

BREAKDOWNS = ["total", "area_of_spend", "scheme_type", "funding_source", "nhs_minimum_spend"]
exp_cats = {b: [] for b in BREAKDOWNS}
exp_rows = []
with open(os.path.join(ROOT, "bcf_expenditure_hwb.csv")) as f:
    for row in csv.DictReader(f):
        code = canon(row["hwb_code"])
        register(code, row["hwb_name"], row["region"], row["year"])
        b = row["breakdown"]
        cat = CAT_FIX[b].get(row["category"], row["category"])
        if b == "area_of_spend":
            assert cat in AREAS, f"unexpected area {cat!r}"
        if cat not in exp_cats[b]:
            exp_cats[b].append(cat)
        exp_rows.append((code, YI[row["year"]], BREAKDOWNS.index(b), (b, cat),
                         0 if row["measure"] == "plan" else 1,
                         round(float(row["amount_gbp"]) / 1000)))

# fix blank regions and canonical names for merged entities
for code, region in REGION_FIX.items():
    if code in entities:
        entities[code]["r"] = region
if "X_BP" in entities:
    entities["X_BP"]["n"] = "Bournemouth & Poole (legacy)"

for code, e in entities.items():
    assert e["r"] in REGIONS, f"{code} has region {e['r']!r}"

# stable entity order: by name
ecodes = sorted(entities, key=lambda c: entities[c]["n"])
EIDX = {c: i for i, c in enumerate(ecodes)}

# order area categories canonically; keep first-seen order elsewhere
exp_cats["area_of_spend"] = [a for a in AREAS if a in exp_cats["area_of_spend"]]
CIDX = {b: {c: i for i, c in enumerate(exp_cats[b])} for b in BREAKDOWNS}

income = [[EIDX[c], y, s, m, v] for c, y, s, m, v in income_rows]
exp = [[EIDX[c], y, b, CIDX[bc[0]][bc[1]], m, v] for c, y, b, bc, m, v in exp_rows]

# aggregate duplicate keys created by entity merges (e.g. Dorset county + UA codes)
def aggregate(rows):
    acc = {}
    for r in rows:
        key = tuple(r[:-1])
        acc[key] = acc.get(key, 0) + r[-1]
    return [list(k) + [v] for k, v in sorted(acc.items())]

n_inc_before, n_exp_before = len(income), len(exp)
income = aggregate(income)
exp = aggregate(exp)

# ── population ───────────────────────────────────────────────────────────────
cur = {}   # (code, mid_year) -> persons
with open(os.path.join(ROOT, "raw/population/mye_utla_2023bounds_2015-2025.csv")) as f:
    for row in csv.DictReader(f):
        cur[(row["GEOGRAPHY_CODE"], int(row["DATE"]))] = int(row["OBS_VALUE"])

# vintage (2018 boundaries): sum single-year-of-age rows for the legacy areas
DORSET_DISTRICTS = ["E07000048", "E07000049", "E07000050", "E07000051",
                    "E07000052", "E07000053"]
vintage_want = {"E06000028", "E06000029", *DORSET_DISTRICTS}
vintage = {}
with open(os.path.join(ROOT, "raw/population/ukdetailedtimeseries20012018",
                       "MYEB1_detailed_population_estimates_series_UK_(2018).csv")) as f:
    r = csv.DictReader(f)
    for row in r:
        c = row["lad2018_code"]
        if c in vintage_want:
            for y in range(2015, 2019):
                vintage[(c, y)] = vintage.get((c, y), 0) + int(row[f"population_{y}"])


def population(code, fy):
    mid = FY_MID[fy]
    if code == "E10000006":                                   # Cumbria = successors
        a, b = cur.get(("E06000063", mid)), cur.get(("E06000064", mid))
        return a + b if a and b else None
    if code == "E10000021":                                   # Northamptonshire = successors
        a, b = cur.get(("E06000061", mid)), cur.get(("E06000062", mid))
        return a + b if a and b else None
    if code == "X_BP":                                        # Bournemouth + Poole (vintage)
        a, b = vintage.get(("E06000028", mid)), vintage.get(("E06000029", mid))
        return a + b if a and b else None
    if code == "E06000059" and YI[fy] <= YI["2018-19"]:       # Dorset county footprint
        vals = [vintage.get((d, mid)) for d in DORSET_DISTRICTS]
        return sum(vals) if all(vals) else None
    return cur.get((code, mid))


pop = [[population(c, y) for y in YEARS] for c in ecodes]

# ── geometry ─────────────────────────────────────────────────────────────────
def rdp(points, eps):
    """Douglas-Peucker on a closed-ish ring (list of [x,y])."""
    if len(points) < 5:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    # closed rings (first == last) make the initial baseline degenerate; anchor
    # the farthest point from the start so the two halves have real baselines
    stack = []
    if math.hypot(points[0][0] - points[-1][0], points[0][1] - points[-1][1]) < 1e-6:
        imax = max(range(1, len(points) - 1),
                   key=lambda i: (points[i][0] - points[0][0]) ** 2 + (points[i][1] - points[0][1]) ** 2)
        keep[imax] = True
        stack += [(0, imax), (imax, len(points) - 1)]
    else:
        stack.append((0, len(points) - 1))
    while stack:
        i0, i1 = stack.pop()
        if i1 <= i0 + 1:
            continue
        x0, y0 = points[i0]
        x1, y1 = points[i1]
        dx, dy = x1 - x0, y1 - y0
        norm = math.hypot(dx, dy)
        dmax, imax = -1.0, -1
        for i in range(i0 + 1, i1):
            if norm < 1e-6:
                d = math.hypot(points[i][0] - x0, points[i][1] - y0)
            else:
                d = abs(dy * (points[i][0] - x0) - dx * (points[i][1] - y0)) / norm
            if d > dmax:
                dmax, imax = d, i
        if dmax > eps:
            keep[imax] = True
            stack.append((i0, imax))
            stack.append((imax, i1))
    return [p for p, k in zip(points, keep) if k]


def ring_area(pts):
    s = 0.0
    for i in range(len(pts) - 1):
        s += pts[i][0] * pts[i + 1][1] - pts[i + 1][0] * pts[i][1]
    return abs(s) / 2.0


with open(os.path.join(ROOT, "raw/geo/ctyua_dec2024_buc_england_27700.json")) as f:
    gj = json.load(f)

xs, ys = [], []
for feat in gj["features"]:
    for ring in feat["geometry"]["rings"]:
        for x, y in ring:
            xs.append(x)
            ys.append(y)
minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
W = 1000.0
scale = (maxx - minx) / W
H = (maxy - miny) / scale

MIN_RING_KM2 = 2.0
features = []
total_pts = 0
for feat in gj["features"]:
    code = feat["attributes"]["CTYUA24CD"]
    rings = sorted(feat["geometry"]["rings"], key=ring_area, reverse=True)
    out_rings = []
    for i, ring in enumerate(rings):
        if i > 0 and ring_area(ring) < MIN_RING_KM2 * 1e6:
            continue
        simplified = rdp(ring, eps=350.0)   # metres; source is 500m-generalised
        q = []
        last = None
        for x, y in simplified:
            p = (round((x - minx) / scale), round((maxy - y) / scale))
            if p != last:
                q.append(p)
                last = p
        if len(q) >= 4:
            out_rings.append([c for pt in q for c in pt])
            total_pts += len(q)
    features.append({"c": code, "r": out_rings})

# ── validation ───────────────────────────────────────────────────────────────
print(f"entities: {len(ecodes)}  income rows: {len(income)} (merged from {n_inc_before})"
      f"  exp rows: {len(exp)} (merged from {n_exp_before})")

fail = 0
tot_i = BREAKDOWNS.index("total")
cat_total_plan = CIDX["total"].get("Total planned expenditure")
nat = {}
for e, y, b, c, m, v in exp:
    if b == tot_i and c == cat_total_plan and m == 0:
        nat[y] = nat.get(y, 0) + v
nat_inc = {}
for e, y, s, m, v in income:
    if m == 0:
        nat_inc[y] = nat_inc.get(y, 0) + v
print("\nNational planned income vs README-validated totals:")
for y, bn in README_TOTALS.items():
    got = nat_inc.get(YI[y], 0) / 1e6
    ok = abs(got - bn) < 0.05
    fail += 0 if ok else 1
    exp_bn = nat.get(YI[y], 0) / 1e6
    print(f"  {y}: income £{got:.2f}bn (README £{bn}bn) {'OK' if ok else 'MISMATCH'}"
          f"  | expenditure £{exp_bn:.2f}bn")

print("\nBreakdown sums vs total (plan, ±0.1%):")
for bname in ["area_of_spend", "scheme_type", "funding_source"]:
    bi = BREAKDOWNS.index(bname)
    by = {}
    for e, y, b, c, m, v in exp:
        if b == bi and m == 0:
            by[y] = by.get(y, 0) + v
    for y, s in sorted(by.items()):
        t = nat.get(y)
        if t:
            d = abs(s - t) / t
            if d > 0.001:
                print(f"  {bname} {YEARS[y]}: off by {d:.2%}")
                fail += 1
print("  (silence = all within tolerance)")

# every entity-year holding data must have a population
missing_pop = set()
for rows in (income, exp):
    for r in rows:
        if pop[r[0]][r[1]] is None:
            missing_pop.add((ecodes[r[0]], YEARS[r[1]]))
if missing_pop:
    fail += 1
    print(f"\nMISSING POPULATION for {sorted(missing_pop)}")
else:
    print("\nPopulation: every entity-year with data has a population value. OK")

eng_pop_2024 = sum(v for (c, y), v in cur.items() if y == 2025 and c[0] == "E" and len(c) == 9
                   and c[:3] in ("E06", "E08", "E09", "E10"))
print(f"England per-head sanity: 2025-26 total £{nat[YI['2025-26']]/1e6:.2f}bn / "
      f"{eng_pop_2024/1e6:.1f}m people = £{nat[YI['2025-26']]*1000/eng_pop_2024:.0f}/head")

# duplicate-key check after merging
keys = set()
for r in exp:
    k = tuple(r[:5])
    assert k not in keys, f"duplicate exp key {k}"
    keys.add(k)

print(f"\ngeometry: {len(features)} polygons, {total_pts} points after simplification")

# ── payload ──────────────────────────────────────────────────────────────────
payload = {
    "years": YEARS,
    "popVintage": {y: FY_MID[y] for y in YEARS},
    "entities": [{"c": c, "n": entities[c]["n"], "r": entities[c]["r"],
                  **({"lgr": LGR_NOTES[c]} if c in LGR_NOTES else {})} for c in ecodes],
    "regions": REGIONS,
    "pop": pop,
    "incomeSources": INCOME_SOURCES,
    "income": income,
    "breakdowns": BREAKDOWNS,
    "expCats": exp_cats,
    "exp": exp,
    "geo": {"w": round(W), "h": round(H), "features": features},
    "bridge": MAP_BRIDGE,
}
blob = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
print(f"payload: {len(blob)/1024:.0f} KB")

with open(os.path.join(ROOT, "dashboard/data.json"), "w") as f:
    f.write(blob)

tpl_path = os.path.join(ROOT, "dashboard/template.html")
if os.path.exists(tpl_path):
    tpl = open(tpl_path).read()
    assert "/*__DATA__*/" in tpl, "template.html lacks /*__DATA__*/ marker"
    out = tpl.replace("/*__DATA__*/", "window.BCF=" + blob + ";", 1)
    with open(os.path.join(ROOT, "dashboard/index.html"), "w") as f:
        f.write(out)
    print(f"wrote dashboard/index.html ({len(out)/1024:.0f} KB)")
else:
    print("dashboard/template.html not found — payload written to data.json only")

sys.exit(1 if fail else 0)
