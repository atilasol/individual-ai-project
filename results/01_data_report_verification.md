# First data report and independent checks

OpenCode v2.2.5, Plan agent, model `opencode/deepseek-v4.1-flash-free`. OpenCode provided the model alias but did not expose a more specific version. Session `ses_dbe673b5fffed28PqVD6EQO275`. See the accompanying [OpenCode transcript](01_opencode_plan_transcript.jsonl), [prompt](01_opencode_plan_prompt.txt), and [read-only inventory supplied with the prompt](01_opencode_input_inventory.md).

The OpenCode report used an inventory of published survey aggregates. It did not open the raw Parquet itself. The checks below queried the raw Parquet independently using [the verification script](../src/00_verify_data_report.sql). Input SHA-256: `d0b6a338397f7ff9368ae6836437d00e3a276fee4c2491eed051e06cbd49742c`.

## Claims verified

1. **Time coverage.** The raw file has 23,040 rows across 10 consecutive Jalali years (1394–1403). All 320 location-year groups, including the national aggregate, contain 72 rows, which gives 2,304 rows each year. Source residence labels are urban, rural and combined. OpenCode's opening description omitted the combined group.
2. **Matched provincial coverage.** Each year has all 31 provinces. All 310 province-years have paired urban and rural observations. All 620 province-year-residence keys have exactly one top-level food row with a recorded amount and one total row with positive gross expenditure. `IR` is excluded. OpenCode suggested checking duplicates on the three-field key. That key is unique only after isolating each row type, because the raw file contains several spending lines for each key.
3. **Food and total row definitions.** The food-and-non-alcoholic-beverages section has `_d.سطح = بخش COICOP`, `_d.گروه هزینه = خوراکی و آشامیدنی غیرالکلی`, and a populated `hbs.expenditure_by_group` field. The total row's `_d` has only the residence dimension, with gross and net values in separate columns. The SQL checks this alignment for all eligible groups and spot-checks Markazi in 1394. Its meat line sits below the food section and is excluded from the numerator to avoid double counting.

## Corrections for the analysis run

- Changing the denominator from gross to net leaves the selected food numerator fixed under the proposed calculation. OpenCode incorrectly said the switch changes both terms. The source rows confirm that the food amount is stored separately from both totals. Any alternate denominator still requires a compatible definition.
- A common currency scaling cancels in a budget share. Relative food prices can shift the share, so interpreting a change as increased food quantities or as a causal effect of inflation is unwarranted.
- The [publisher](https://huggingface.co/datasets/Farmaanaa/iran_household_expenditure_hbs) describes these as annual, survey-weighted household aggregates. Exact gross and net expenditure components and their alignment with category sums still need confirmation before the planned denominator checks.

This phase was limited to data structure and eligibility checks. No budget shares or changes in gaps were calculated.
