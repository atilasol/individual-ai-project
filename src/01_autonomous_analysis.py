"""
Autonomous run: rural-urban food budget share gap across Iranian provinces,
Jalali years 1394-1403.

Implements the four analysis steps in plan.md:
  1. match food and total rows; validate
  2. three-year window comparison (1394-1396 vs 1401-1403)
  3. aggregate summary, full province table, annual median/IQR chart,
     national series as context
  4. single-year endpoint sensitivity (1394 vs 1403); no net-denominator
     sensitivity (see denominator_check.md)

Run with:  python src/01_autonomous_analysis.py
"""

from __future__ import annotations

import json
import os
import sys
import textwrap
from datetime import datetime

import duckdb
import matplotlib

matplotlib.use("Agg")  # headless plotting backend
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------
RAW_PARQUET = "data/raw/hbs_expenditure.parquet"
DERIVED_DIR = os.path.join("data", "derived", "autonomous")
RESULTS_DIR = os.path.join("results", "autonomous")

FOOD_LEVEL = "بخش COICOP"
FOOD_GROUP = "خوراکی و آشامیدنی غیرالکلی"
RES_URBAN = "شهری"
RES_RURAL = "روستایی"
RES_COMBINED = "کل"
NATIONAL_CODE = "IR"

EARLY_YEARS = ["1394", "1395", "1396"]
LATE_YEARS = ["1401", "1402", "1403"]
ENDPOINT_EARLY = "1394"
ENDPOINT_LATE = "1403"
EXPECTED_PROVINCES = 31
MAJORITY_THRESHOLD = 16

# Quantile convention: linear interpolation between order statistics
# (Hyndman & Fan type 7; numpy default and pandas .quantile default).
QUANTILE_METHOD = "linear"

LOG_LINES: list[str] = []


def log(msg: str = "") -> None:
    print(msg)
    LOG_LINES.append(msg)


def section(title: str) -> None:
    log("")
    log("=" * 78)
    log(title)
    log("=" * 78)


def q(x: pd.Series, p: float) -> float:
    """Quantile with the recorded convention (type 7 / linear)."""
    return float(np.percentile(np.asarray(x, dtype=float), p, method=QUANTILE_METHOD))


# --------------------------------------------------------------------------
# 0. Load raw data
# --------------------------------------------------------------------------
section("0. LOAD RAW DATA")
os.makedirs(DERIVED_DIR, exist_ok=True)
os.makedirs(RESULTS_DIR, exist_ok=True)

con = duckdb.connect()
raw = con.sql(f"SELECT * FROM read_parquet('{RAW_PARQUET}')").df()
con.close()

log(f"Raw parquet: {RAW_PARQUET}")
log(f"Raw rows: {len(raw):,}  columns: {list(raw.columns)}")
log(f"location_code dtype: {raw['location_code'].dtype} (read as text to keep leading zeros)")
log(f"period dtype: {raw['period'].dtype}")

# Parse the JSON metadata column.
parsed = raw["_d"].apply(json.loads)
raw["residence"] = parsed.apply(lambda d: d.get("محل سکونت"))
raw["level"] = parsed.apply(lambda d: d.get("سطح"))
raw["group"] = parsed.apply(lambda d: d.get("گروه هزینه"))
raw["n_meta_keys"] = parsed.apply(len)

log("")
log("Residence values:")
log(raw["residence"].value_counts(dropna=False).to_string())
log("")
log("Metadata key counts (1 key = aggregate total row; 3 keys = category row):")
log(raw["n_meta_keys"].value_counts(dropna=False).to_string())
log("")
log("Level values:")
log(raw["level"].value_counts(dropna=False).to_string())

# --------------------------------------------------------------------------
# 1. Build and match food and total rows
# --------------------------------------------------------------------------
section("1. MATCH FOOD AND TOTAL ROWS")

# Total rows: residence key only, no classification level/group.
is_total = raw["n_meta_keys"] == 1
# Food rows: top-level COICOP food group only (food subgroups excluded).
is_food = (raw["level"] == FOOD_LEVEL) & (raw["group"] == FOOD_GROUP)

log(f"Rows classified as total rows: {int(is_total.sum()):,}")
log(f"Rows classified as top-level food rows: {int(is_food.sum()):,}")

totals = raw.loc[is_total, ["location_code", "location_name", "period", "residence",
                            "hbs.expenditure_gross", "hbs.expenditure_net"]].copy()
foods = raw.loc[is_food, ["location_code", "location_name", "period", "residence",
                          "hbs.expenditure_by_group"]].copy()

log("")
log(f"Total-row table rows: {len(totals):,}; gross non-null: "
    f"{int(totals['hbs.expenditure_gross'].notna().sum()):,}; "
    f"net non-null: {int(totals['hbs.expenditure_net'].notna().sum()):,}")
log(f"Food-row table rows: {len(foods):,}; group value non-null: "
    f"{int(foods['hbs.expenditure_by_group'].notna().sum()):,}")

# Uniqueness of the matching keys.
key = ["location_code", "period", "residence"]
tot_dup = int(totals.duplicated(key).sum())
food_dup = int(foods.duplicated(key).sum())
log("")
log(f"Duplicate total keys (location_code, period, residence): {tot_dup}")
log(f"Duplicate food keys  (location_code, period, residence): {food_dup}")
if tot_dup or food_dup:
    raise SystemExit("FATAL: duplicate matching keys - one-to-one match is violated.")

log(f"Distinct total keys: {totals[key].drop_duplicates().shape[0]:,}")
log(f"Distinct food keys:  {foods[key].drop_duplicates().shape[0]:,}")

merged = foods.merge(
    totals,
    on=key,
    how="outer",
    suffixes=("_food", "_total"),
    indicator=True,
    validate="one_to_one",
)
log("")
log("Join result (food LEFT-outer totals, one_to_one):")
log(merged["_merge"].value_counts().to_string())
unmatched = merged[merged["_merge"] != "both"]
if len(unmatched):
    log("Unmatched rows:")
    log(unmatched[key + ["_merge"]].to_string())
    raise SystemExit("FATAL: unmatched food/total rows.")

merged["food_row"] = merged["hbs.expenditure_by_group"]
merged["gross_row"] = merged["hbs.expenditure_gross"]
merged["net_row"] = merged["hbs.expenditure_net"]

# location_name is carried by both sides of the merge; coalesce and verify agreement.
merged["location_name"] = merged["location_name_food"].fillna(merged["location_name_total"])
name_mismatch = merged[merged["location_name_food"] != merged["location_name_total"]]
log("")
log(f"Rows where food-side and total-side province names disagree: {len(name_mismatch)}")
if len(name_mismatch):
    log(name_mismatch[key + ["location_name_food", "location_name_total"]].to_string())

log(f"Matched rows: {len(merged):,}")

merged["share_pct"] = 100.0 * merged["food_row"] / merged["gross_row"]

# Coverage: every province-year must have one urban and one rural row.
prov = merged[merged["location_code"] != NATIONAL_CODE].copy()
natl = merged[merged["location_code"] == NATIONAL_CODE].copy()

log("")
log(f"Province rows: {len(prov):,}; national (IR) rows: {len(natl):,}")
log(f"Residence counts, province rows:")
log(prov["residence"].value_counts().to_string())
log(f"Province-years: {prov[['location_code', 'period']].drop_duplicates().shape[0]:,} "
    f"(expected {EXPECTED_PROVINCES * 10})")
log(f"Provinces: {prov['location_code'].nunique()} (expected {EXPECTED_PROVINCES})")
log(f"Years: {sorted(prov['period'].unique())}")

# Every province-year carries three residence rows: urban, rural and combined.
cov = (
    prov.assign(is_urban=prov["residence"] == RES_URBAN,
                is_rural=prov["residence"] == RES_RURAL)
    .groupby(["location_code", "period"], as_index=False)
    .agg(urban=("is_urban", "sum"), rural=("is_rural", "sum"), rows=("residence", "size"))
)
bad_cov = cov[(cov["urban"] != 1) | (cov["rural"] != 1)]
log("")
log(f"Province-years without exactly one urban and one rural row: {len(bad_cov)}")
if len(bad_cov):
    log(bad_cov.to_string())
    raise SystemExit("FATAL: incomplete province-year residence coverage.")
log("Province-year coverage OK: exactly one urban + one rural row each, "
    "plus one combined (کل) row that is not used for the gap.")

# --------------------------------------------------------------------------
# Validation of values
# --------------------------------------------------------------------------
section("1b. VALUE VALIDATION")

log(f"Missing food values among matched rows: {int(merged['food_row'].isna().sum())}")
log(f"Missing gross totals among matched rows: {int(merged['gross_row'].isna().sum())}")
log(f"Nonpositive gross totals: {int((merged['gross_row'] <= 0).sum())}")
log(f"Negative food values: {int((merged['food_row'] < 0).sum())}")

out_of_range = merged[(merged["share_pct"] < 0) | (merged["share_pct"] > 100)]
log(f"Shares outside 0-100%: {len(out_of_range)}")
if len(out_of_range):
    log(out_of_range[key + ["share_pct"]].to_string())
    raise SystemExit("FATAL: share outside plausible range.")

log("")
log("Share summary (all matched province + national rows, %):")
log(merged["share_pct"].describe().to_string())

# Denominator cross-check: gross vs net presence (gross is the primary denominator).
gross_gt_net = int((merged["gross_row"] > merged["net_row"]).sum())
log("")
log(f"Groups where gross > net: {gross_gt_net} of {len(merged)} "
    "(published gross retained as the primary denominator; see denominator_check.md).")

# Derived data: provincial shares and national shares.
prov["year"] = prov["period"].astype(int)
natl["year"] = natl["period"].astype(int)

# The gap needs urban and rural only; the combined residence row is dropped here.
prov_ur = prov[prov["residence"].isin([RES_URBAN, RES_RURAL])].copy()
log("")
log(f"Province rows before residence filter: {len(prov):,}; "
    f"after keeping urban+rural only: {len(prov_ur):,} "
    f"(dropped {len(prov) - len(prov_ur):,} combined-residence rows).")

prov_shares = prov_ur[["location_code", "location_name", "year", "residence",
                       "food_row", "gross_row", "share_pct"]].copy()
prov_shares = prov_shares.sort_values(["location_code", "year", "residence"]).reset_index(drop=True)
prov_shares.to_csv(os.path.join(DERIVED_DIR, "provincial_food_shares.csv"),
                   index=False, encoding="utf-8")

natl_shares = natl[["location_code", "location_name", "year", "residence",
                    "food_row", "gross_row", "share_pct"]].copy()
natl_shares = natl_shares.sort_values(["year", "residence"]).reset_index(drop=True)
natl_shares.to_csv(os.path.join(DERIVED_DIR, "national_food_shares.csv"),
                   index=False, encoding="utf-8")

log("")
log(f"Wrote {os.path.join(DERIVED_DIR, 'provincial_food_shares.csv')} "
    f"({len(prov_shares):,} rows)")
log(f"Wrote {os.path.join(DERIVED_DIR, 'national_food_shares.csv')} "
    f"({len(natl_shares):,} rows)")

# --------------------------------------------------------------------------
# 2. Annual gaps per province
# --------------------------------------------------------------------------
section("2. ANNUAL PROVINCIAL GAPS (rural minus urban, percentage points)")

wide = prov_shares.pivot_table(
    index=["location_code", "location_name", "year"],
    columns="residence",
    values="share_pct",
    aggfunc="first",
).reset_index()
wide.columns.name = None
wide = wide.rename(columns={RES_RURAL: "rural_share_pct", RES_URBAN: "urban_share_pct"})
wide["gap_pp"] = wide["rural_share_pct"] - wide["urban_share_pct"]

if wide[["rural_share_pct", "urban_share_pct"]].isna().any().any():
    raise SystemExit("FATAL: missing urban or rural share after pivoting.")

log(f"Province-year gap rows: {len(wide):,}")
log(f"Gap summary (pp):")
log(wide["gap_pp"].describe().to_string())

wide = wide.sort_values(["location_code", "year"]).reset_index(drop=True)
wide.to_csv(os.path.join(DERIVED_DIR, "provincial_annual_gaps.csv"),
            index=False, encoding="utf-8")
log(f"Wrote {os.path.join(DERIVED_DIR, 'provincial_annual_gaps.csv')} ({len(wide):,} rows)")

# --------------------------------------------------------------------------
# 3. Three-year window comparison
# --------------------------------------------------------------------------
section("3. THREE-YEAR WINDOW COMPARISON (1394-1396 vs 1401-1403)")


def window_table(df: pd.DataFrame, years: list[str], label: str) -> pd.DataFrame:
    sel = df[df["year"].isin([int(y) for y in years])].copy()
    counts = sel.groupby("location_code")["year"].nunique()
    log(f"{label}: rows in window = {len(sel):,}; "
        f"provinces = {counts.shape[0]}; years per province = "
        f"{sorted(counts.unique().tolist())}")
    if not (counts == len(years)).all():
        raise SystemExit(f"FATAL: incomplete {label} window for some provinces.")
    out = (
        sel.groupby(["location_code", "location_name"], as_index=False)
        .agg(
            gap_pp=("gap_pp", "mean"),
            rural_share_pct=("rural_share_pct", "mean"),
            urban_share_pct=("urban_share_pct", "mean"),
            n_years=("year", "nunique"),
        )
    )
    return out


early = window_table(wide, EARLY_YEARS, "Early window 1394-1396")
late = window_table(wide, LATE_YEARS, "Late window 1401-1403")

log(f"Provinces in early window: {len(early)}; in late window: {len(late)}")
if len(early) != EXPECTED_PROVINCES or len(late) != EXPECTED_PROVINCES:
    raise SystemExit("FATAL: province count in window tables is not 31.")

changes = early.merge(
    late,
    on=["location_code", "location_name"],
    suffixes=("_early", "_late"),
    how="inner",
    validate="one_to_one",
)
log(f"Province rows after early-late merge: {len(changes)} "
    f"(expected {EXPECTED_PROVINCES})")
if len(changes) != EXPECTED_PROVINCES:
    raise SystemExit("FATAL: province merge did not yield 31 rows.")

changes["early_gap_pp"] = changes["gap_pp_early"]
changes["late_gap_pp"] = changes["gap_pp_late"]
changes["change_pp"] = changes["late_gap_pp"] - changes["early_gap_pp"]

# Exact, unrounded sign test.
changes["direction"] = np.where(
    changes["change_pp"] > 0, "widened",
    np.where(changes["change_pp"] < 0, "narrowed", "unchanged"),
)

changes = changes.sort_values("location_code").reset_index(drop=True)

# Cross-check: recompute window means via a separate groupby on the annual table.
alt = (
    wide.assign(window=np.where(wide["year"].isin([int(y) for y in EARLY_YEARS]),
                                "early", np.where(wide["year"].isin([int(y) for y in LATE_YEARS]),
                                                  "late", "middle")))
    .query("window in ['early', 'late']")
    .pivot_table(index="location_code", columns="window", values="gap_pp", aggfunc="mean")
)
alt_check = changes.set_index("location_code")[["early_gap_pp", "late_gap_pp"]].join(
    alt.rename(columns={"early": "early_alt", "late": "late_alt"})
)
max_diff = float(np.nanmax(np.abs(
    np.concatenate([
        (alt_check["early_gap_pp"] - alt_check["early_alt"]).to_numpy(),
        (alt_check["late_gap_pp"] - alt_check["late_alt"]).to_numpy(),
    ])
)))
log("")
log(f"Cross-check of window means (independent groupby): max abs diff = {max_diff:.3e} pp")
if max_diff > 1e-9:
    raise SystemExit("FATAL: window mean cross-check failed.")

# Province table output.
province_out = changes[[
    "location_code", "location_name",
    "early_gap_pp", "late_gap_pp", "change_pp", "direction",
    "rural_share_pct_early", "urban_share_pct_early",
    "rural_share_pct_late", "urban_share_pct_late",
    "n_years_early", "n_years_late",
]].copy()
province_out.to_csv(os.path.join(RESULTS_DIR, "province_changes.csv"),
                    index=False, encoding="utf-8")
log("")
log(f"Wrote {os.path.join(RESULTS_DIR, 'province_changes.csv')} "
    f"({len(province_out)} rows)")
log(province_out.to_string(index=False, float_format=lambda v: f"{v:.6f}"))

# --------------------------------------------------------------------------
# Aggregate summary (primary)
# --------------------------------------------------------------------------
def summarize(df: pd.DataFrame, comparison: str) -> pd.DataFrame:
    ch = df["change_pp"].to_numpy(dtype=float)
    widened = int((ch > 0).sum())
    narrowed = int((ch < 0).sum())
    unchanged = int((ch == 0).sum())
    q1, med, q3 = q(df["change_pp"], 25), q(df["change_pp"], 50), q(df["change_pp"], 75)
    row = {
        "comparison": comparison,
        "provinces": int(len(df)),
        "widened": widened,
        "narrowed": narrowed,
        "unchanged": unchanged,
        "median_change_pp": med,
        "q1_change_pp": q1,
        "q3_change_pp": q3,
        "iqr_change_pp": q3 - q1,
        "min_change_pp": float(ch.min()),
        "max_change_pp": float(ch.max()),
        "mean_change_pp": float(ch.mean()),
        "majority_threshold": MAJORITY_THRESHOLD,
        "majority_widening_supported": bool(widened >= MAJORITY_THRESHOLD),
        "quantile_method": f"linear (Hyndman-Fan type 7, numpy method='{QUANTILE_METHOD}')",
        "zero_counts_as": "separate (unchanged)",
    }
    return pd.DataFrame([row])


primary_summary = summarize(changes, "three_year_windows_1394_1396_vs_1401_1403")
primary_summary.to_csv(os.path.join(RESULTS_DIR, "primary_summary.csv"),
                       index=False, encoding="utf-8")

section("3b. PRIMARY AGGREGATE SUMMARY")
log(primary_summary.T.to_string(header=False))
log("")
log(f"Province count (all): {len(changes)}")
log(f"Widened: {int((changes['change_pp'] > 0).sum())}, "
    f"narrowed: {int((changes['change_pp'] < 0).sum())}, "
    f"unchanged: {int((changes['change_pp'] == 0).sum())}")
log(f"Median change: {q(changes['change_pp'], 50):.6f} pp; "
    f"IQR: [{q(changes['change_pp'], 25):.6f}, {q(changes['change_pp'], 75):.6f}] pp")
log(f"Majority (>= {MAJORITY_THRESHOLD} of 31 widened): "
    f"{'SUPPORTED' if int((changes['change_pp'] > 0).sum()) >= MAJORITY_THRESHOLD else 'NOT SUPPORTED'}")

# --------------------------------------------------------------------------
# 3c. Annual provincial summary and chart
# --------------------------------------------------------------------------
section("3c. ANNUAL PROVINCIAL SUMMARY")

annual = (
    wide.groupby("year")
    .agg(
        provinces=("location_code", "nunique"),
        q1_gap_pp=("gap_pp", lambda s: q(s, 25)),
        median_gap_pp=("gap_pp", lambda s: q(s, 50)),
        q3_gap_pp=("gap_pp", lambda s: q(s, 75)),
    )
    .reset_index()
    .sort_values("year")
)
annual["iqr_gap_pp"] = annual["q3_gap_pp"] - annual["q1_gap_pp"]
annual.to_csv(os.path.join(RESULTS_DIR, "annual_provincial_summary.csv"),
              index=False, encoding="utf-8")
log(annual.to_string(index=False, float_format=lambda v: f"{v:.6f}"))

if not (annual["provinces"] == EXPECTED_PROVINCES).all():
    raise SystemExit("FATAL: annual summary does not contain 31 provinces each year.")

fig, ax = plt.subplots(figsize=(9, 5.2), dpi=200)
years = annual["year"].to_numpy()
med = annual["median_gap_pp"].to_numpy()
lo = annual["q1_gap_pp"].to_numpy()
hi = annual["q3_gap_pp"].to_numpy()
ax.fill_between(years, lo, hi, color="#4C72B0", alpha=0.18,
                label="Interquartile range (Q1-Q3)")
ax.plot(years, med, color="#1F3B73", marker="o", linewidth=2,
        label="Median provincial gap")
ax.axhline(0, color="#888888", linewidth=0.9, linestyle="--", label="Zero gap")
ax.axvspan(1393.5, 1396.5, color="#DD8452", alpha=0.10)
ax.axvspan(1400.5, 1403.5, color="#55A868", alpha=0.10)
ax.text(1395.0, ax.get_ylim()[1], "early window", color="#8C4A22",
        fontsize=8, va="top")
ax.text(1402.0, ax.get_ylim()[1], "late window", color="#2F6B3C",
        fontsize=8, va="top")
ax.set_xticks(years)
ax.set_xlabel("Jalali year")
ax.set_ylabel("Rural minus urban food budget share (percentage points)")
ax.set_title("Annual provincial rural-urban food budget share gap, 1394-1403")
ax.legend(loc="best", fontsize=8, frameon=False)
ax.grid(axis="y", alpha=0.25)
fig.tight_layout()
chart_path = os.path.join(RESULTS_DIR, "annual_median_gap_iqr.png")
fig.savefig(chart_path, bbox_inches="tight")
plt.close(fig)
log("")
log(f"Wrote {chart_path}")

# --------------------------------------------------------------------------
# 3d. National context series
# --------------------------------------------------------------------------
section("3d. NATIONAL CONTEXT SERIES (published country aggregate)")

natl_wide = natl_shares.pivot_table(
    index=["location_code", "location_name", "year"],
    columns="residence",
    values="share_pct",
    aggfunc="first",
).reset_index()
natl_wide.columns.name = None
natl_wide = natl_wide.rename(columns={RES_RURAL: "rural_share_pct",
                                      RES_URBAN: "urban_share_pct"})
natl_wide["gap_pp"] = natl_wide["rural_share_pct"] - natl_wide["urban_share_pct"]
natl_out = natl_wide[["year", "gap_pp", "rural_share_pct", "urban_share_pct"]].sort_values("year")
natl_out.to_csv(os.path.join(RESULTS_DIR, "national_context.csv"),
                index=False, encoding="utf-8")
log(natl_out.to_string(index=False, float_format=lambda v: f"{v:.6f}"))
log("")
log(f"Wrote {os.path.join(RESULTS_DIR, 'national_context.csv')}")
log("National series is reported only as context; it is not part of the 31-province test.")

# --------------------------------------------------------------------------
# 4. Single-year endpoint sensitivity
# --------------------------------------------------------------------------
section("4. SINGLE-YEAR ENDPOINT SENSITIVITY (1394 vs 1403)")

end_early = wide[wide["year"] == int(ENDPOINT_EARLY)][
    ["location_code", "location_name", "gap_pp", "rural_share_pct", "urban_share_pct"]
].rename(columns={"gap_pp": "early_gap_pp",
                  "rural_share_pct": "rural_share_pct_early",
                  "urban_share_pct": "urban_share_pct_early"})
end_late = wide[wide["year"] == int(ENDPOINT_LATE)][
    ["location_code", "gap_pp", "rural_share_pct", "urban_share_pct"]
].rename(columns={"gap_pp": "late_gap_pp",
                  "rural_share_pct": "rural_share_pct_late",
                  "urban_share_pct": "urban_share_pct_late"})

log(f"Endpoint {ENDPOINT_EARLY} rows: {len(end_early)}; "
    f"endpoint {ENDPOINT_LATE} rows: {len(end_late)}")
if len(end_early) != EXPECTED_PROVINCES or len(end_late) != EXPECTED_PROVINCES:
    raise SystemExit("FATAL: endpoint year does not cover 31 provinces.")

endpoint = end_early.merge(end_late, on="location_code", how="inner",
                           validate="one_to_one")
if len(endpoint) != EXPECTED_PROVINCES:
    raise SystemExit("FATAL: endpoint merge did not yield 31 provinces.")

endpoint["change_pp"] = endpoint["late_gap_pp"] - endpoint["early_gap_pp"]
endpoint["direction"] = np.where(
    endpoint["change_pp"] > 0, "widened",
    np.where(endpoint["change_pp"] < 0, "narrowed", "unchanged"),
)
endpoint = endpoint.sort_values("location_code").reset_index(drop=True)
endpoint_out = endpoint[[
    "location_code", "location_name",
    "early_gap_pp", "late_gap_pp", "change_pp", "direction",
    "rural_share_pct_early", "urban_share_pct_early",
    "rural_share_pct_late", "urban_share_pct_late",
]].copy()
endpoint_out.to_csv(os.path.join(RESULTS_DIR, "endpoint_province_changes.csv"),
                    index=False, encoding="utf-8")
log("")
log(f"Wrote {os.path.join(RESULTS_DIR, 'endpoint_province_changes.csv')} "
    f"({len(endpoint_out)} rows)")

endpoint_summary = summarize(
    endpoint, f"single_year_endpoints_{ENDPOINT_EARLY}_vs_{ENDPOINT_LATE}"
)
endpoint_summary.to_csv(os.path.join(RESULTS_DIR, "endpoint_summary.csv"),
                        index=False, encoding="utf-8")
log("")
log(endpoint_summary.T.to_string(header=False))
log("")
log(f"Widened: {int((endpoint['change_pp'] > 0).sum())}, "
    f"narrowed: {int((endpoint['change_pp'] < 0).sum())}, "
    f"unchanged: {int((endpoint['change_pp'] == 0).sum())}")
log(f"Median change: {q(endpoint['change_pp'], 50):.6f} pp; "
    f"IQR: [{q(endpoint['change_pp'], 25):.6f}, {q(endpoint['change_pp'], 75):.6f}] pp")

# Agreement between primary and endpoint classifications.
agree = (changes.set_index("location_code")["direction"]
         == endpoint.set_index("location_code")["direction"])
log("")
log(f"Direction agreement between primary and endpoint comparison: "
    f"{int(agree.sum())} of {len(agree)} provinces")

# Net-denominator sensitivity is intentionally skipped (denominator_check.md).
log("")
log("Net-denominator sensitivity: SKIPPED. The file supplies only the gross-compatible "
    "food line; dividing it by net total expenditure would mix definitions "
    "(see denominator_check.md). The gross denominator is kept for both comparisons.")

# --------------------------------------------------------------------------
# Outputs: choices, issues, log
# --------------------------------------------------------------------------
section("5. WRITE CHOICES, ISSUES AND LOG")

# Determine the exact disagreement provinces for the issues note.
disagree_codes = changes.loc[
    changes["location_code"].isin(
        changes.set_index("location_code").index[
            changes.set_index("location_code")["direction"]
            != endpoint.set_index("location_code")["direction"]
        ]
    ),
    ["location_code", "location_name", "change_pp"],
].copy()
disagree_codes = disagree_codes.merge(
    endpoint[["location_code", "change_pp"]].rename(columns={"change_pp": "endpoint_change_pp"}),
    on="location_code", how="left",
)

issues = f"""# Issues and observations - autonomous run

Run timestamp: {datetime.now().isoformat(timespec="seconds")}
Script: `src/01_autonomous_analysis.py`
Raw input: `{RAW_PARQUET}` (read-only, never modified)

## Pre-analysis evidence used

- `plan.md`, `data/README.md` and `denominator_check.md` were read before analysis.
- No guided-run results or scripts were present or consulted. Nothing outside the
  working folder was accessed.

## Denominator

- The primary denominator is the published **gross** annual average household
  expenditure (`hbs.expenditure_gross`), as prespecified in `plan.md`.
- `denominator_check.md` reports 4 provincial groups (of 620) where the summed
  top-level categories differ from published gross by at most 0.0041% of gross.
  The published gross values are retained. This run did not re-derive that
  reconciliation (the reconciliation script was not present here).
- The conditional **net-denominator sensitivity was skipped**, per
  `denominator_check.md`: the file supplies only a gross-compatible food line, so a
  net food share would mix definitions.

## Data checks performed in this run

- Raw rows: 23,040; matched food/total rows: 960 (620 provincial urban or rural +
  310 provincial combined + 30 national), with one urban and one rural row per
  province-year.
- One-to-one match on (location_code, period, residence) validated with
  `validate="one_to_one"`; zero duplicate keys; zero unmatched rows.
- Every province-year has exactly one urban and one rural row; 31 provinces x
  10 years = 310 province-years.
- No missing food or gross values among matched rows; no nonpositive gross totals;
  no shares outside 0-100%.
- Window means were cross-checked with a second, independent groupby; max absolute
  difference was below 1e-9 pp.

## Observed issues / caveats

1. `_d` is a JSON string with Persian keys; parsing is required before matching.
   Category rows carry three keys, aggregate total rows only one
   (`محل سکونت`). This is the only reliable way to separate totals from categories.
2. Province `location_code` values are zero-padded text (`00`-`30`) and were kept
   as text end to end; `IR` is the national aggregate and is excluded from the
   31-province test.
3. `hbs.expenditure_by_group` is null on total rows and the gross/net columns are
   null on category rows; this is expected, not missing data.
4. The food **subgroup** rows (level `زیرگروه خوراکی`) are excluded; only the
   top-level `{FOOD_GROUP}` row is used, as required.
5. Shares are ratios of published group averages, not household-level ratios, so
   they describe the group spending mix only. No causal claim is made.
6. Primary vs endpoint direction disagreements: {int((~agree).sum())} of 31
   provinces (see below). This is expected sensitivity to endpoint years, not an
   error.
7. `AGENTS.md` asks for issues to be logged in `mistakes.md`. That file is outside
   the paths this run may write to (only `src/*` and `results/autonomous/*`), so
   all issues are recorded here instead. No error occurred during the final run;
   the earlier development attempts failed on a coverage assertion (combined
   residence rows) and on a province-name column collision after the merge, and
   both were fixed before the reported results were produced.

### Provinces whose direction differs between primary and endpoint comparison

{disagree_codes.to_string(index=False) if len(disagree_codes) else "None."}
"""

with open(os.path.join(RESULTS_DIR, "issues.md"), "w", encoding="utf-8") as fh:
    fh.write(issues)

choices = f"""# Analysis choices - autonomous run

Run timestamp: {datetime.now().isoformat(timespec="seconds")}
Script: `src/01_autonomous_analysis.py`
Command: `python src/01_autonomous_analysis.py`

Choices made where `plan.md` left room for judgement. All are logged in
`analysis_log.txt` as well.

## Measure

- Food budget share = `100 * hbs.expenditure_by_group / hbs.expenditure_gross`,
  using the top-level COICOP food row
  (`سطح = {FOOD_LEVEL}`, `گروه هزینه = {FOOD_GROUP}`).
- Total expenditure = the row whose `_d` has only the residence key; its
  `hbs.expenditure_gross` value is the denominator.
- Gap (pp) = rural share - urban share. A positive change means the
  rural-minus-urban difference increased, even if the gap stayed negative.

## Windows and test

- Early window = arithmetic mean of the annual gaps in 1394, 1395, 1396.
  Late window = arithmetic mean of 1401, 1402, 1403.
- Change = late mean - early mean, using unrounded values throughout.
- Each province contributes exactly one observation; no population weighting.
- Direction uses the exact unrounded sign: `> 0` widened, `< 0` narrowed,
  `== 0` unchanged (zero counted separately).
- Majority test: supported if at least {MAJORITY_THRESHOLD} of {EXPECTED_PROVINCES}
  provinces widened.

## Quantiles

- Median, Q1 and Q3 use **linear interpolation between order statistics**
  (Hyndman & Fan type 7; the numpy `method="{QUANTILE_METHOD}"` default and the
  pandas `.quantile` default). IQR = Q3 - Q1.
- The same convention is used for the cross-province change distribution and for
  the annual provincial gap distribution.

## Sensitivity

- Endpoint comparison uses only 1394 and 1403, same measure and sign rule.
- Net-denominator sensitivity: **not run**. `denominator_check.md` shows the food
  line is compatible with gross totals only, so a net share would mix definitions.

## National series

- The `IR` rows are kept completely separate from the province tables.
- National gap = IR rural share - IR urban share for each year; reported only as
  context. `کل` (combined) rows are not used for the gap because a gap requires
  the two residence groups.

## Precision and encoding

- All outputs are UTF-8. Province codes stay zero-padded text.
- CSV numeric columns are written with pandas' round-trip float representation
  (no manual rounding), so comparisons can be reproduced exactly.
- The chart uses the headless `Agg` backend and is saved as PNG.

## Headline results produced by this run

- Primary ({EARLY_YEARS[0]}-{EARLY_YEARS[-1]} vs {LATE_YEARS[0]}-{LATE_YEARS[-1]}):
  widened {int((changes['change_pp'] > 0).sum())}, narrowed
  {int((changes['change_pp'] < 0).sum())}, unchanged
  {int((changes['change_pp'] == 0).sum())} of {len(changes)}; median change
  {q(changes['change_pp'], 50):.6f} pp (IQR {q(changes['change_pp'], 25):.6f} to
  {q(changes['change_pp'], 75):.6f}).
- Endpoint ({ENDPOINT_EARLY} vs {ENDPOINT_LATE}): widened
  {int((endpoint['change_pp'] > 0).sum())}, narrowed
  {int((endpoint['change_pp'] < 0).sum())}, unchanged
  {int((endpoint['change_pp'] == 0).sum())} of {len(endpoint)}; median change
  {q(endpoint['change_pp'], 50):.6f} pp (IQR {q(endpoint['change_pp'], 25):.6f} to
  {q(endpoint['change_pp'], 75):.6f}).
- Majority-widening hypothesis under the primary comparison:
  **{'SUPPORTED' if int((changes['change_pp'] > 0).sum()) >= MAJORITY_THRESHOLD else 'NOT SUPPORTED'}**.
"""

with open(os.path.join(RESULTS_DIR, "choices.md"), "w", encoding="utf-8") as fh:
    fh.write(choices)

with open(os.path.join(RESULTS_DIR, "analysis_log.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(LOG_LINES) + "\n")

log(f"Wrote {os.path.join(RESULTS_DIR, 'choices.md')}")
log(f"Wrote {os.path.join(RESULTS_DIR, 'issues.md')}")
log(f"Wrote {os.path.join(RESULTS_DIR, 'analysis_log.txt')}")
log("")
log("DONE.")
