"""Build HWB-level BCF income and expenditure tables from NHS England planning data files."""
import re
import pandas as pd
from openpyxl import load_workbook
from pivotcache import read_cache

RAW = 'raw'
HWB_RE = re.compile(r'^E(06|08|09|10)\d{6}$')

SRC = {
    '2017-19': 'BCF 2017-19 planning data (NHS England, 2018)',
    '2018-19': 'BCF 2018-19 planning data (NHS England, 2018)',
    '2019-20': 'BCF 2019-20 planning data (NHS England, 2020)',
    '2021-22': 'BCF 2021-22 planning data (NHS England, 2022)',
    '2022-23': 'BCF 2022-23 planning data (NHS England, 2023)',
    '2023-25': 'BCF 2023-25 planning data (NHS England, 2024)',
    '2025-26': 'BCF 2025-26 planning data (NHS England, 2025)',
    '2026-27': 'BCF 2026-27 planning data (NHS England, 2026)',
}

REGION_STD = {'NEY': 'North East and Yorkshire', 'NW': 'North West', 'SE': 'South East',
              'SW': 'South West', 'East': 'East of England'}


def sheet_rows(file, sheet):
    wb = load_workbook(f'{RAW}/{file}', read_only=True, data_only=True)
    ws = wb[sheet]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    wb.close()
    return rows


def xlsb_rows(file, sheet):
    from pyxlsb import open_workbook
    with open_workbook(f'{RAW}/{file}') as wb:
        with wb.get_sheet(sheet) as sh:
            return [[c.v for c in r] for r in sh.rows()]


def num(v):
    if v is None or v == '' or isinstance(v, str) and not v.strip().lstrip('-').replace('.', '', 1).replace(',', '').isdigit():
        try:
            return float(v)
        except (TypeError, ValueError):
            return None
    return float(str(v).replace(',', ''))


def norm_name(s):
    s = str(s).lower().replace('&', 'and').replace('.', '').replace(',', '')
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r'^(city of|county of) ', '', s)
    s = re.sub(r' (city of|county of)$', '', s)
    return s


# ---------- lookups built from files that carry both code and name ----------
name2code, code2region = {}, {}


def learn(code, name, region=None):
    if code and name and HWB_RE.match(str(code)):
        name2code.setdefault(norm_name(name), str(code))
        if region:
            code2region.setdefault(str(code), REGION_STD.get(region, region))


income_parts, exp_parts = [], []


def inc(year, code, name, region, source, measure, amount, pub):
    if amount is None:
        return
    income_parts.append(dict(year=year, hwb_code=code, hwb_name=name, region=region,
                             funding_source=source, measure=measure, amount_gbp=amount,
                             source_publication=SRC[pub]))


def exp(year, code, name, region, breakdown, category, measure, amount, pub):
    if amount is None:
        return
    exp_parts.append(dict(year=year, hwb_code=code, hwb_name=name, region=region,
                          breakdown=breakdown, category=category, measure=measure,
                          amount_gbp=amount, source_publication=SRC[pub]))


# =====================================================================
# Pass 1: harvest code/name/region lookups from the pivot caches
# =====================================================================
for f, n in [('bcf_2022-23.xlsx', 1), ('bcf_2023-25.xlsx', 1)]:
    fields, rows = read_cache(f'{RAW}/{f}', n)
    ci, ni, ri = fields.index('Code'), fields.index('HWB'), fields.index('Region')
    for r in rows:
        learn(r[ci], r[ni], r[ri])

# =====================================================================
# INCOME
# =====================================================================
# --- 2016-17: total only, from 2017-19 file, Funding Sources Backsheet col K ---
for r in sheet_rows('bcf_2017-19.xlsx', 'Funding Sources Backsheet'):
    code, name = r[4], r[5]
    if code and HWB_RE.match(str(code)):
        learn(code, name)
        # Column labelled 'Total BCF Funding 2016/17' but verified to be the CCG minimum
        # contribution (per-HWB ratio to 2017-18 CCG minimum = the published 1.79% uplift)
        inc('2016-17', code, name, None, 'NHS minimum contribution',
            'plan', num(r[10]), '2017-19')

# --- 2017-18: 17-18 Funding sheet, rows 25+ ---
rows = sheet_rows('bcf_2017-19.xlsx', '17-18 Funding')
for r in rows[24:]:
    code, name = r[4], r[5]
    if code and HWB_RE.match(str(code)):
        learn(code, name)
        for col, src in [(6, 'Disabled Facilities Grant'), (7, 'Improved Better Care Fund'),
                         (8, 'NHS minimum contribution'), (9, 'Additional LA contribution'),
                         (10, 'Additional NHS contribution')]:
            inc('2017-18', code, name, None, src, 'plan', num(r[col]), '2017-19')

# --- 2018-19: refresh publication, I&E Backsheet ---
for r in sheet_rows('bcf_2018-19.xlsx', 'I&E Backsheet'):
    code, name = r[4], r[5]
    if code and HWB_RE.match(str(code)):
        learn(code, name)
        for col, src in [(6, 'Disabled Facilities Grant'), (7, 'Improved Better Care Fund'),
                         (8, 'NHS minimum contribution'), (9, 'Additional LA contribution'),
                         (10, 'Additional NHS contribution')]:
            inc('2018-19', code, name, None, src, 'plan', num(r[col]), '2018-19')

# --- 2019-20 and 2021-22: Income backsheets (same layout) ---
for f, year, pub in [('bcf_2019-20.xlsx', '2019-20', '2019-20'), ('bcf_2021-22.xlsx', '2021-22', '2021-22')]:
    for r in sheet_rows(f, 'Income backsheet'):
        code, name = r[3], r[4]
        if code and HWB_RE.match(str(code)):
            learn(code, name)
            for col, src in [(5, 'Disabled Facilities Grant'), (6, 'NHS minimum contribution'),
                             (7, 'Improved Better Care Fund'), (8, 'Winter Pressures Grant'),
                             (9, 'Additional LA contribution'), (10, 'Additional NHS contribution')]:
                inc(year, code, name, None, src, 'plan', num(r[col]), pub)

# --- 2020-21, 2022-23, 2023-24, 2024-25: from pivot caches ---
CACHE_INC_PLAN = [('DFG', 'Disabled Facilities Grant'), ('iBCF', 'Improved Better Care Fund'),
                  ('ICB/CCG_Minimum_Contribution', 'NHS minimum contribution'),
                  ('Planning_Additional_LA_Contribution', 'Additional LA contribution'),
                  ('Planning_Additional_CCG_Contribution', 'Additional NHS contribution'),
                  ('Discharge_Fund_Plan_LA_Spend', 'Discharge Fund (LA)'),
                  ('Discharge_Fund_Plan_ICB_Spend', 'Discharge Fund (ICB)')]
CACHE_INC_ACT = [('Actual_LA_Additional', 'Additional LA contribution'),
                 ('Actual_CCG_Additional', 'Additional NHS contribution'),
                 ('Discharge_Fund_Actual_LA_Spend', 'Discharge Fund (LA)'),
                 ('Discharge_Fund_Actual_ICB_Spend', 'Discharge Fund (ICB)')]


def cache_income(file, pub, years, actual_only_years=frozenset(), emit_actuals=True):
    fields, rows = read_cache(f'{RAW}/{file}', 1)
    idx = {k: fields.index(k) for k in fields}
    for r in rows:
        yr = str(r[idx['Year']]).replace('/', '-')
        yr = yr[:5] + yr[7:] if len(yr) == 9 else yr  # 2022-23 style
        if yr not in years and yr not in actual_only_years:
            continue
        code, name, region = r[idx['Code']], r[idx['HWB']], r[idx['Region']]
        if emit_actuals:
            for field, src in CACHE_INC_ACT:
                if field in idx:
                    inc(yr, code, name, region, src, 'actual', num(r[idx[field]]), pub)
            if 'Actual_Total_Expenditure' in idx:
                exp(yr, code, name, region, 'total', 'Total expenditure', 'actual',
                    num(r[idx['Actual_Total_Expenditure']]), pub)
        if yr not in years:
            continue
        for field, src in CACHE_INC_PLAN:
            if field in idx:
                inc(yr, code, name, region, src, 'plan', num(r[idx[field]]), pub)
        # HWB-year total expenditure also lives in this cache
        # (2020-21 total comes from the Historic Planned Spend sheet instead)
        if 'Plan_Total_Expenditure' in idx and yr != '2020-21':
            exp(yr, code, name, region, 'total', 'Total planned expenditure', 'plan',
                num(r[idx['Plan_Total_Expenditure']]), pub)
        for field, cat in [('NHS Commissioned Out of Hospital spend from the minimum CCG allo',
                            'NHS commissioned out-of-hospital spend from NHS minimum (planned)'),
                           ('Adult Social Care services spend from the minimum CCG allocation',
                            'Adult social care spend from NHS minimum (planned)'),
                           ('OOH_from_NHS_min_fund',
                            'NHS commissioned out-of-hospital spend from NHS minimum (mandated)'),
                           ('ASC_from_NHS_min_fund',
                            'Adult social care spend from NHS minimum (mandated)')]:
            if field in idx:
                exp(yr, code, name, region, 'nhs_minimum_spend', cat, 'plan', num(r[idx[field]]), pub)


cache_income('bcf_2022-23.xlsx', '2022-23', {'2022-23'}, emit_actuals=False)
cache_income('bcf_2023-25.xlsx', '2023-25', {'2020-21', '2023-24', '2024-25'},
             actual_only_years={'2021-22', '2022-23'})

# --- 2025-26: Income sheet HWB table (names only) ---
rows = sheet_rows('bcf_2025-26.xlsx', 'Income')
started = False
for r in rows:
    if r[2] == 'HWB':
        started = True
        continue
    if started:
        name = r[2]
        if not name or name == 'Grand Total':
            continue
        code = name2code.get(norm_name(name))
        for col, src in [(3, 'Disabled Facilities Grant'), (4, 'Local Authority Better Care Grant'),
                         (5, 'NHS minimum contribution'), (7, 'Additional NHS contribution'),
                         (8, 'Additional LA contribution')]:
            inc('2025-26', code, name, None, src, 'plan', num(r[col]), '2025-26')

# =====================================================================
# EXPENDITURE
# =====================================================================
# --- totals for 2015-16, 2016-17, 2020-21 from Historic Planned Spend (2025-26 file) ---
hist = sheet_rows('bcf_2025-26.xlsx', 'Historic Planned Spend')
hdr = hist[0]
for r in hist[1:]:
    name = r[0]
    if not name:
        continue
    code = name2code.get(norm_name(name))
    for col, yr in [(1, '2015-16'), (2, '2016-17'), (6, '2020-21')]:
        exp(yr, code, name, None, 'total', 'Total planned expenditure', 'plan', num(r[col]), '2025-26')

# --- 2016-17/2017-18/2018-19(original) items from 2017-19 Expenditure Backsheet ---
NONACUTE = ['Mental Health', 'Community Health', 'Continuing Care', 'Primary Care', 'Social Care', 'Other']
for r in sheet_rows('bcf_2017-19.xlsx', 'Expenditure Backsheet'):
    code, name = r[4], r[5]
    if not (code and HWB_RE.match(str(code))):
        continue
    exp('2016-17', code, name, None, 'nhs_minimum_spend',
        'Social care spend from NHS minimum (planned)', 'plan', num(r[6]), '2017-19')
    exp('2016-17', code, name, None, 'nhs_minimum_spend',
        'NHS commissioned out-of-hospital ringfenced spend', 'plan', num(r[21]), '2017-19')
    exp('2016-17', code, name, None, 'nhs_minimum_spend',
        'Non-acute spend from NHS minimum (total)', 'plan', num(r[24]), '2017-19')
    # 2017-18
    exp('2017-18', code, name, None, 'total', 'Total planned expenditure', 'plan', num(r[27]), '2017-19')
    exp('2017-18', code, name, None, 'nhs_minimum_spend',
        'Social care spend from NHS minimum (planned)', 'plan', num(r[7]), '2017-19')
    exp('2017-18', code, name, None, 'nhs_minimum_spend',
        'NHS commissioned out-of-hospital ringfenced spend', 'plan', num(r[22]), '2017-19')
    for i, area in enumerate(NONACUTE):
        exp('2017-18', code, name, None, 'nhs_minimum_spend',
            f'Non-acute NHS minimum spend: {area}', 'plan', num(r[9 + i]), '2017-19')

# --- 2018-19 (refresh) expenditure from I&E Backsheet ---
AREAS7 = ['Acute', 'Mental Health', 'Community Health', 'Continuing Care', 'Primary Care', 'Social Care', 'Other']
for r in sheet_rows('bcf_2018-19.xlsx', 'I&E Backsheet'):
    code, name = r[4], r[5]
    if not (code and HWB_RE.match(str(code))):
        continue
    exp('2018-19', code, name, None, 'total', 'Total planned expenditure', 'plan', num(r[28]), '2018-19')
    for i, area in enumerate(AREAS7):
        exp('2018-19', code, name, None, 'area_of_spend', area, 'plan', num(r[12 + i]), '2018-19')
    exp('2018-19', code, name, None, 'nhs_minimum_spend',
        'Social care spend from NHS minimum (planned)', 'plan', num(r[19]), '2018-19')
    exp('2018-19', code, name, None, 'nhs_minimum_spend',
        'NHS commissioned out-of-hospital spend from NHS minimum (mandated)', 'plan', num(r[20]), '2018-19')
    exp('2018-19', code, name, None, 'nhs_minimum_spend',
        'NHS commissioned out-of-hospital spend from NHS minimum (planned)', 'plan', num(r[21]), '2018-19')
    for i, area in enumerate(NONACUTE):
        exp('2018-19', code, name, None, 'nhs_minimum_spend',
            f'Non-acute NHS minimum spend: {area}', 'plan', num(r[22 + i]), '2018-19')

# --- 2019-20 and 2021-22 Expenditure backsheets ---
def backsheet_exp(file, year, pub):
    rows = sheet_rows(file, 'Expenditure backsheet')
    hdr = rows[5]
    n_col = len(hdr)
    # locate section boundaries from row 5 group labels
    groups = rows[4]
    sec = {}
    for i, g in enumerate(groups):
        if g:
            sec[str(g).strip()] = i
    fs_start, st_start, aos_start = sec['Funding Sources'], sec['Scheme Types'], sec['Area of Spend']
    for r in rows[6:]:
        code, name = r[3], r[4]
        if not (code and HWB_RE.match(str(code))):
            continue
        exp(year, code, name, None, 'total', 'Total planned expenditure', 'plan', num(r[5]), pub)
        exp(year, code, name, None, 'nhs_minimum_spend',
            'NHS commissioned out-of-hospital spend from NHS minimum (mandated)', 'plan', num(r[6]), pub)
        exp(year, code, name, None, 'nhs_minimum_spend',
            'Adult social care spend from NHS minimum (mandated)', 'plan', num(r[7]), pub)
        exp(year, code, name, None, 'nhs_minimum_spend',
            'NHS commissioned out-of-hospital spend from NHS minimum (planned)', 'plan', num(r[8]), pub)
        exp(year, code, name, None, 'nhs_minimum_spend',
            'Adult social care spend from NHS minimum (planned)', 'plan', num(r[9]), pub)
        fs_map = {'DFG': 'Disabled Facilities Grant', 'Minimum CCG Contribution': 'NHS minimum contribution',
                  'iBCF': 'Improved Better Care Fund', 'Winter Pressures Grant': 'Winter Pressures Grant',
                  'Additional LA Contribution': 'Additional LA contribution',
                  'Additional CCG Contribution': 'Additional NHS contribution'}
        for i in range(fs_start, st_start):
            exp(year, code, name, None, 'funding_source', fs_map.get(str(hdr[i]).strip(), str(hdr[i]).strip()),
                'plan', num(r[i]), pub)
        for i in range(st_start, aos_start):
            exp(year, code, name, None, 'scheme_type', str(hdr[i]).strip(), 'plan', num(r[i]), pub)
        for i in range(aos_start, n_col):
            if hdr[i]:
                exp(year, code, name, None, 'area_of_spend', str(hdr[i]).strip(), 'plan', num(r[i]), pub)


backsheet_exp('bcf_2019-20.xlsx', '2019-20', '2019-20')
backsheet_exp('bcf_2021-22.xlsx', '2021-22', '2021-22')

# --- 2022-23 / 2023-25: scheme-level caches aggregated to HWB level ---
def cache_schemes(file, cache_n, pub, years, fmap):
    fields, rows = read_cache(f'{RAW}/{file}', cache_n)
    idx = {k: fields.index(k) for k in fields}
    agg = {}
    for r in rows:
        yr = str(r[idx['Year']]).replace('/', '-')
        yr = yr[:5] + yr[7:] if len(yr) == 9 else yr
        if yr not in years:
            continue
        code, name, region = r[idx['Code']], r[idx['Health and Wellbeing Board']], r[idx['Region']]
        amt = num(r[idx[fmap['amount']]])
        if amt is None:
            continue
        for breakdown, field in [('scheme_type', fmap['scheme_type']),
                                 ('area_of_spend', fmap['area_of_spend']),
                                 ('funding_source', fmap['funding_source'])]:
            cat = r[idx[field]]
            cat = str(cat).strip() if cat not in (None, '') else 'Not specified'
            key = (yr, code, name, region, breakdown, cat)
            agg[key] = agg.get(key, 0.0) + amt
    for (yr, code, name, region, breakdown, cat), amt in agg.items():
        exp(yr, code, name, region, breakdown, cat, 'plan', amt, pub)


SCHEME_FMAP = dict(amount='Expenditure', scheme_type='Scheme Type', area_of_spend='Area of Spend',
                   funding_source='Source of Funding')
cache_schemes('bcf_2022-23.xlsx', 2, '2022-23', {'2022-23'}, SCHEME_FMAP)
cache_schemes('bcf_2023-25.xlsx', 3, '2023-25', {'2023-24', '2024-25'}, SCHEME_FMAP)

# --- 2025-26: scheme cache (no Year/Code fields) + PE1 sheet for totals/ASC minimum ---
fields, rows = read_cache(f'{RAW}/bcf_2025-26.xlsx', 3)
idx = {k: fields.index(k) for k in fields}
agg = {}
for r in rows:
    name = r[idx['HWB']]
    amt = num(r[idx['Expenditure for 2025-26 (£)']])
    if amt is None or not name:
        continue
    for breakdown, field in [('scheme_type', 'Activity (clean)'), ('area_of_spend', 'Area of Spend'),
                             ('funding_source', 'Source of Funding')]:
        cat = r[idx[field]]
        cat = str(cat).strip() if cat not in (None, '') else 'Not specified'
        key = (name, breakdown, cat)
        agg[key] = agg.get(key, 0.0) + amt
for (name, breakdown, cat), amt in agg.items():
    exp('2025-26', name2code.get(norm_name(name)), name, None, breakdown, cat, 'plan', amt, '2025-26')

rows = sheet_rows('bcf_2025-26.xlsx', 'Planned Expenditure 1')
started = False
for r in rows:
    if r[0] == 'HWB':
        started = True
        continue
    if started:
        name = r[0]
        if not name or name == 'Grand Total':
            continue
        code = name2code.get(norm_name(name))
        exp('2025-26', code, name, None, 'total', 'Total planned expenditure', 'plan', num(r[4]), '2025-26')
        exp('2025-26', code, name, None, 'nhs_minimum_spend',
            'Adult social care spend from NHS minimum (mandated)', 'plan', num(r[1]), '2025-26')
        exp('2025-26', code, name, None, 'nhs_minimum_spend',
            'Adult social care spend from NHS minimum (planned)', 'plan', num(r[2]), '2025-26')

# =====================================================================
# 2026-27 (binary .xlsb workbook; needs pyxlsb). Same template as 2025-26, but the
# flat scheme sheet has no Area of Spend column, so area_of_spend is not available.
# =====================================================================
rows = xlsb_rows('bcf_2026-27.xlsb', 'Income')
started = False
for r in rows:
    if r[0] == 'HWB':
        started = True
        continue
    if started:
        name = r[0]
        if not name or name == 'Total':
            continue
        code = name2code.get(norm_name(name))
        for col, src in [(1, 'Disabled Facilities Grant'), (2, 'Local Authority Better Care Grant'),
                         (3, 'NHS minimum contribution'), (4, 'Additional NHS contribution'),
                         (5, 'Additional LA contribution')]:
            inc('2026-27', code, name, None, src, 'plan', num(r[col]), '2026-27')

rows = xlsb_rows('bcf_2026-27.xlsb', 'Planned Expenditure 1')
# two tables share the same header row; the first is by region, the second by HWB
hdr_rows = [i for i, r in enumerate(rows) if r[0] == 'HWB' and r[3] == 'HWB']
for r in rows[hdr_rows[-1] + 1:]:
    if True:
        name = r[0]
        if not name or name == 'Grand Total':
            continue
        code = name2code.get(norm_name(name))
        exp('2026-27', code, name, None, 'total', 'Total planned expenditure', 'plan', num(r[5]), '2026-27')
        exp('2026-27', code, name, None, 'nhs_minimum_spend',
            'Adult social care spend from NHS minimum (mandated)', 'plan', num(r[1]), '2026-27')
        exp('2026-27', code, name, None, 'nhs_minimum_spend',
            'Adult social care spend from NHS minimum (planned)', 'plan', num(r[2]), '2026-27')

agg = {}
for r in xlsb_rows('bcf_2026-27.xlsb', '4 expenditure all schemes')[1:]:
    name, amt = r[0], num(r[9])
    if amt is None or not name:            # 63 template/error rows carry no amount
        continue
    for breakdown, col in [('scheme_type', 4), ('funding_source', 7)]:
        cat = str(r[col]).replace('\xa0', ' ').strip() if r[col] not in (None, '') else 'Not specified'
        key = (name, breakdown, cat)
        agg[key] = agg.get(key, 0.0) + amt
for (name, breakdown, cat), amt in agg.items():
    exp('2026-27', name2code.get(norm_name(name)), name, None, breakdown, cat, 'plan', amt, '2026-27')

# =====================================================================
# Assemble, fill codes/regions, validate, write
# =====================================================================
inc_df = pd.DataFrame(income_parts)
exp_df = pd.DataFrame(exp_parts)

for df in (inc_df, exp_df):
    df['hwb_code'] = df.apply(lambda r: r['hwb_code'] or name2code.get(norm_name(r['hwb_name']), ''), axis=1)
    df['region'] = df.apply(lambda r: r['region'] if r['region'] else code2region.get(r['hwb_code'], ''), axis=1)
    df['region'] = df['region'].map(lambda x: REGION_STD.get(x, x))
    df['amount_gbp'] = df['amount_gbp'].round(2)
    df.sort_values(['year', 'hwb_name'], inplace=True, kind='stable')

inc_df = inc_df[['year', 'hwb_code', 'hwb_name', 'region', 'funding_source', 'measure',
                 'amount_gbp', 'source_publication']]
exp_df = exp_df[['year', 'hwb_code', 'hwb_name', 'region', 'breakdown', 'category', 'measure',
                 'amount_gbp', 'source_publication']]

inc_df.to_csv('bcf_income_hwb.csv', index=False)
exp_df.to_csv('bcf_expenditure_hwb.csv', index=False)

# ---------------- validation report ----------------
pd.set_option('display.width', 200)
print('=== INCOME: rows, HWBs and £ by year (plan only) ===')
p = inc_df[inc_df.measure == 'plan']
print(p.groupby('year').agg(rows=('amount_gbp', 'size'), hwbs=('hwb_code', 'nunique'),
                            total_bn=('amount_gbp', lambda s: round(s.sum() / 1e9, 3))))
print('\n=== INCOME: missing codes ===', p[p.hwb_code == ''].hwb_name.unique())
print('\n=== EXPENDITURE: totals by year (breakdown=total, plan) ===')
t = exp_df[(exp_df.breakdown == 'total') & (exp_df.measure == 'plan')]
print(t.groupby('year').agg(hwbs=('hwb_code', 'nunique'), total_bn=('amount_gbp', lambda s: round(s.sum() / 1e9, 3))))
print('\n=== EXPENDITURE: sum by breakdown/year should be ~equal within year ===')
chk = exp_df[exp_df.measure == 'plan'].groupby(['year', 'breakdown']).amount_gbp.sum().unstack() / 1e9
print(chk.round(3))
print('\n=== EXPENDITURE: missing codes ===', exp_df[exp_df.hwb_code == ''].hwb_name.unique())
print('\nWrote bcf_income_hwb.csv (%d rows), bcf_expenditure_hwb.csv (%d rows)' % (len(inc_df), len(exp_df)))
