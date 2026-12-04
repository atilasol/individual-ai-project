# Analysis choices - autonomous run

Run timestamp: 2026-12-04T16:34:49
Script: `src/01_autonomous_analysis.py`
Command: `python src/01_autonomous_analysis.py`

Choices made where `plan.md` left room for judgement. All are logged in
`analysis_log.txt` as well.

## Measure

- Food budget share = `100 * hbs.expenditure_by_group / hbs.expenditure_gross`,
  using the top-level COICOP food row
  (`سطح = بخش COICOP`, `گروه هزینه = خوراکی و آشامیدنی غیرالکلی`).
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
- Majority test: supported if at least 16 of 31
  provinces widened.

## Quantiles

- Median, Q1 and Q3 use **linear interpolation between order statistics**
  (Hyndman & Fan type 7; the numpy `method="linear"` default and the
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

- Primary (1394-1396 vs 1401-1403):
  widened 12, narrowed
  19, unchanged
  0 of 31; median change
  -0.371470 pp (IQR -1.224535 to
  1.834582).
- Endpoint (1394 vs 1403): widened
  12, narrowed
  19, unchanged
  0 of 31; median change
  -0.743925 pp (IQR -2.451407 to
  0.937237).
- Majority-widening hypothesis under the primary comparison:
  **NOT SUPPORTED**.
