
## plan.md
9: The hypothesis is supported under the primary comparison if at least 16 of 31 provinces have a strictly positive change in the gap. If 15 or fewer do, the majority-widening hypothesis is unsupported. Zero changes count separately from narrowing. Keep all unrounded values for comparisons.
10: 
11: ## Data and measure
12: 
13: Use the Farmaanaa household expenditure file, derived from the Statistical Center of Iran's Household Expenditure and Income Survey. The downloaded file has matching urban and rural food and total expenditure figures for all 31 provinces in each of the 10 years. Keep the national aggregate separate. See [the data dictionary](data/README.md).
14: 
15: For each province, year and residence type, compute **food budget share (%) = 100 × reported average expenditure on food and non-alcoholic beverages ÷ reported average gross total household expenditure**. Use only the top-level food category. Check the gross denominator against the published definitions and reconcile it to the top-level expenditure categories where possible. Record any discrepancies and seek approval for a plan change if the definition proves incompatible.
16: 
17: The share is a ratio of two published group averages. It describes the group's aggregate spending mix. The **gap (percentage points)** is rural share minus urban share. A positive change means that the rural-minus-urban difference increased, even if it remained below zero.
18: 
19: ## Analysis
20: 
21: 1. Match food and total rows by province code, Jalali year and residence. Check that the match is one-to-one and that each province-year has one urban and one rural share. Check for missing values, nonpositive totals and shares outside 0–100%.
22: 2. For each province, average the annual gaps in **1394–1396** and in **1401–1403**. Subtract the early average from the late average. Three-year windows reduce the influence of a single endpoint year. Give each province one vote in the majority test.
23: 3. Report the count of provinces that widened, narrowed or stayed unchanged, the median and interquartile range of their changes, and a table with all 31 provinces. Plot the annual median provincial gap with the interquartile range to show when shifts occurred. Report the separately published national series only as context.
24: 4. Repeat the comparison using just 1394 and 1403 to check sensitivity to the endpoint windows. If the documentation supports a compatible net total, repeat with that denominator and label it separately. Keep the main definition fixed unless an incompatibility requires an approved change.

## src/02_guided_analysis.py
49:     shares = food.merge(totals, on=KEY, how='outer', validate='one_to_one', indicator=True)
50:     print(f'One-to-one outer join produced {len(shares)} rows: {shares["_merge"].value_counts().to_dict()}')
51:     require(shares['_merge'].eq('both').all(), 'Food or total rows are unmatched')
52:     expected = pd.MultiIndex.from_product([PROVINCES + ['IR'], YEARS, ['urban', 'rural']], names=KEY)
53:     matched = shares.set_index(KEY).sort_index()
54:     require(matched.index.equals(expected.sort_values()), 'Unexpected location, year or residence coverage')
55:     food_value = 'hbs.expenditure_by_group'
56:     gross_value = 'hbs.expenditure_gross'
57:     require(np.isfinite(shares[[food_value, gross_value]]).to_numpy().all(), 'Missing or non-finite amounts')
58:     require(shares[gross_value].gt(0).all(), 'Gross totals must be positive')
59:     shares['food_share_pct'] = 100 * shares[food_value] / shares[gross_value]
60:     require(shares['food_share_pct'].between(0, 100).all(), 'Food shares must be within 0–100%')

## src/02_guided_analysis.py
89:     for label, years in [('early', early), ('late', late)]:
90:         selected = provinces.loc[provinces['year'].isin(years)]
91:         grouped = selected.groupby(keys, sort=True)['gap_pp']
92:         require(len(grouped) == 31 and grouped.size().eq(len(years)).all(), f'Incomplete {label} window')
93:         print(f'{len(provinces)} provincial rows -> {len(selected)} in {label} window -> {len(grouped)} province means')
94:         windows.append(grouped.mean().rename(f'{label}_gap_pp').reset_index())
95:     merged = windows[0].merge(windows[1], on=keys, how='outer', validate='one_to_one', indicator=True)
96:     require(len(merged) == 31 and merged['_merge'].eq('both').all(), 'Window comparison does not match all 31 provinces')
97:     print(f'Matched {len(merged)} province window pairs')
98:     merged['change_pp'] = merged['late_gap_pp'] - merged['early_gap_pp']
99:     merged['direction'] = np.select([merged['change_pp'].gt(0), merged['change_pp'].lt(0)],
100:                                     ['widened', 'narrowed'], default='unchanged')
101:     return merged.drop(columns='_merge').sort_values('location_code')
102: 
103: 
104: def primary_windows():
105:     provinces, _ = panel()

## src/01_autonomous_analysis.py
187: log(f"Residence counts, province rows:")
188: log(prov["residence"].value_counts().to_string())
189: log(f"Province-years: {prov[['location_code', 'period']].drop_duplicates().shape[0]:,} "
190:     f"(expected {EXPECTED_PROVINCES * 10})")
191: log(f"Provinces: {prov['location_code'].nunique()} (expected {EXPECTED_PROVINCES})")
192: log(f"Years: {sorted(prov['period'].unique())}")
193: 
194: # Every province-year carries three residence rows: urban, rural and combined.
195: cov = (
196:     prov.assign(is_urban=prov["residence"] == RES_URBAN,
197:                 is_rural=prov["residence"] == RES_RURAL)
198:     .groupby(["location_code", "period"], as_index=False)
199:     .agg(urban=("is_urban", "sum"), rural=("is_rural", "sum"), rows=("residence", "size"))
200: )
201: bad_cov = cov[(cov["urban"] != 1) | (cov["rural"] != 1)]
202: log("")
203: log(f"Province-years without exactly one urban and one rural row: {len(bad_cov)}")
204: if len(bad_cov):
205:     log(bad_cov.to_string())
206:     raise SystemExit("FATAL: incomplete province-year residence coverage.")
207: log("Province-year coverage OK: exactly one urban + one rural row each, "
208:     "plus one combined (کل) row that is not used for the gap.")
209: 
210: # --------------------------------------------------------------------------
211: # Validation of values
212: # --------------------------------------------------------------------------
213: section("1b. VALUE VALIDATION")
214: 
215: log(f"Missing food values among matched rows: {int(merged['food_row'].isna().sum())}")
216: log(f"Missing gross totals among matched rows: {int(merged['gross_row'].isna().sum())}")
217: log(f"Nonpositive gross totals: {int((merged['gross_row'] <= 0).sum())}")
218: log(f"Negative food values: {int((merged['food_row'] < 0).sum())}")
219: 
220: out_of_range = merged[(merged["share_pct"] < 0) | (merged["share_pct"] > 100)]
221: log(f"Shares outside 0-100%: {len(out_of_range)}")
222: if len(out_of_range):
223:     log(out_of_range[key + ["share_pct"]].to_string())
224:     raise SystemExit("FATAL: share outside plausible range.")

## src/01_autonomous_analysis.py
298: def window_table(df: pd.DataFrame, years: list[str], label: str) -> pd.DataFrame:
299:     sel = df[df["year"].isin([int(y) for y in years])].copy()
300:     counts = sel.groupby("location_code")["year"].nunique()
301:     log(f"{label}: rows in window = {len(sel):,}; "
302:         f"provinces = {counts.shape[0]}; years per province = "
303:         f"{sorted(counts.unique().tolist())}")
304:     if not (counts == len(years)).all():
305:         raise SystemExit(f"FATAL: incomplete {label} window for some provinces.")
306:     out = (
307:         sel.groupby(["location_code", "location_name"], as_index=False)
308:         .agg(
309:             gap_pp=("gap_pp", "mean"),
310:             rural_share_pct=("rural_share_pct", "mean"),
311:             urban_share_pct=("urban_share_pct", "mean"),
312:             n_years=("year", "nunique"),
313:         )

## src/01_autonomous_analysis.py
437: annual = (
438:     wide.groupby("year")
439:     .agg(
440:         provinces=("location_code", "nunique"),
441:         q1_gap_pp=("gap_pp", lambda s: q(s, 25)),
442:         median_gap_pp=("gap_pp", lambda s: q(s, 50)),
443:         q3_gap_pp=("gap_pp", lambda s: q(s, 75)),
444:     )
445:     .reset_index()
446:     .sort_values("year")
447: )
448: annual["iqr_gap_pp"] = annual["q3_gap_pp"] - annual["q1_gap_pp"]
449: annual.to_csv(os.path.join(RESULTS_DIR, "annual_provincial_summary.csv"),
450:               index=False, encoding="utf-8")
451: log(annual.to_string(index=False, float_format=lambda v: f"{v:.6f}"))
452: 
453: if not (annual["provinces"] == EXPECTED_PROVINCES).all():
454:     raise SystemExit("FATAL: annual summary does not contain 31 provinces each year.")

## src/04_compare_runs.py
13: 
14: def compare_file(guided, autonomous, file, keys, columns, expected_keys):
15:     left = load(guided, file)
16:     right = load(autonomous, file)
17:     joined = left.merge(right, on=keys, suffixes=('_guided', '_autonomous'), how='outer', validate='one_to_one', indicator=True)
18:     if len(joined) != expected_keys or not joined['_merge'].eq('both').all():
19:         raise ValueError(f'{file}: {joined["_merge"].value_counts()}')
20:     print(f'{file}: {len(joined)} matched keys')
21:     for column in columns:
22:         a = joined[f'{column}_guided']
23:         b = joined[f'{column}_autonomous']
24:         if pd.api.types.is_numeric_dtype(a) and not pd.api.types.is_bool_dtype(a):
25:             if not (np.isfinite(a).all() and np.isfinite(b).all()):
26:                 raise ValueError(f'{file}: missing or non-finite {column}')
27:             print(f'  {column}: largest absolute difference {abs(a - b).max():.14g}')
28:         else:
29:             print(f'  {column}: {(a != b).sum()} differences')
30:     return joined
31: 
32: 

## results/autonomous/comparison_checks.txt
1: province_changes.csv: 31 matched keys
2:   early_gap_pp: largest absolute difference 0
3:   late_gap_pp: largest absolute difference 0
4:   change_pp: largest absolute difference 0
5:   direction: 0 differences
6:   guided: widened/narrowed/unchanged=(12, 19, 0); Q1/median/Q3=-1.2245346814, -0.371470250066, 1.83458186193
7:   autonomous: widened/narrowed/unchanged=(12, 19, 0); Q1/median/Q3=-1.2245346814, -0.371470250066, 1.83458186193
8: endpoint_province_changes.csv: 31 matched keys
9:   early_gap_pp: largest absolute difference 0
10:   late_gap_pp: largest absolute difference 0
11:   change_pp: largest absolute difference 0
12:   direction: 0 differences
13:   guided: widened/narrowed/unchanged=(12, 19, 0); Q1/median/Q3=-2.45140738227, -0.743925156783, 0.937236604795
14:   autonomous: widened/narrowed/unchanged=(12, 19, 0); Q1/median/Q3=-2.45140738227, -0.743925156783, 0.937236604795
15: annual_provincial_summary.csv: 10 matched keys
16:   provinces: largest absolute difference 0
17:   q1_gap_pp: largest absolute difference 0
18:   median_gap_pp: largest absolute difference 0
19:   q3_gap_pp: largest absolute difference 0
20: national_context.csv: 10 matched keys
21:   gap_pp: largest absolute difference 0
22: Provincial annual gaps: 310 matched keys
23:   urban_share_pct: largest absolute difference 0
24:   rural_share_pct: largest absolute difference 0
25:   gap_pp: largest absolute difference 0
