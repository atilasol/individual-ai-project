# Issues and observations - autonomous run

Run timestamp: 2026-12-04T16:34:49
Script: `src/01_autonomous_analysis.py`
Raw input: `data/raw/hbs_expenditure.parquet` (read-only, never modified)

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
   top-level `خوراکی و آشامیدنی غیرالکلی` row is used, as required.
5. Shares are ratios of published group averages, not household-level ratios, so
   they describe the group spending mix only. No causal claim is made.
6. Primary vs endpoint direction disagreements: 8 of 31
   provinces (see below). This is expected sensitivity to endpoint years, not an
   error.
7. `AGENTS.md` asks for issues to be logged in `mistakes.md`. That file is outside
   the paths this run may write to (only `src/*` and `results/autonomous/*`), so
   all issues are recorded here instead. No error occurred during the final run;
   the earlier development attempts failed on a coverage assertion (combined
   residence rows) and on a province-name column collision after the merge, and
   both were fixed before the reported results were produced.

### Provinces whose direction differs between primary and endpoint comparison

location_code      location_name  change_pp  endpoint_change_pp
           05           کرمانشاه   2.364545           -1.939934
           10             اصفهان  -0.934277            0.958345
           15             لرستان   2.438669           -0.924116
           17 کهگیلویه وبویراحمد  -0.954370            0.477176
           26              قزوین   2.776368           -0.060697
           28       خراسان شمالی  -1.632199            0.731658
           29       خراسان جنوبی   2.001715           -0.231309
           30              البرز  -0.212255            1.575834
