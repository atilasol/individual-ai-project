# Guided OpenCode run

## Result

The prespecified majority-widening hypothesis was unsupported. The signed rural-minus-urban food budget gap increased in 12 provinces, decreased in 19 and stayed unchanged in zero. The median change was −0.37 percentage points. Q1 was −1.22 and Q3 was +1.83 percentage points. These are changes from the 1394–1396 average to the 1401–1403 average within each province. See [the primary summary](primary_summary.csv) and [all province changes](province_changes.csv).

The 1394-to-1403 comparison also gave 12 increases and 19 decreases, with a median change of −0.74 percentage points. Eight provinces reversed direction between the two comparisons (codes `05`, `10`, `15`, `17`, `26`, `28`, `29`, and `30`). The overall finding is consistent across the two comparisons, while the classification of an individual province can depend on the comparison window. See [the endpoint summary](endpoint_summary.csv) and [the province table](endpoint_province_changes.csv).

The [annual chart](annual_provincial_gap.png) and [annual statistics](annual_provincial_summary.csv) show the median and middle 50% of provincial gaps within each year. The [national series](national_context.csv) comes directly from the published national aggregate and is shown separately. The analysis describes the composition of reported spending and does not identify causes or household welfare effects.

## Workflow and verification

1. [Denominator check](00_denominator.md). Retained published gross expenditure. The net comparison was skipped because the file lacks a compatible net food numerator.
2. Match and validate the food and gross total rows. The 640 one-to-one matches yielded 310 provincial annual gaps and 10 national values for context.
3. Compare the early and late windows. Each window contained 93 annual provincial observations and produced 31 province means.
4. Summarize scope and dispersion, plot the annual provincial distribution, and save the national context separately. Counts use the exact sign of unrounded changes. Quartiles use linear interpolation.
5. Repeat with the first and last survey years using identical definitions, province set and threshold.

The [OpenCode session](opencode_session.json) records the prompts and responses for each of the four analysis steps. OpenCode v2.2.5 used the Plan agent and the course-approved alias `opencode/deepseek-v4.1-flash-free`. The provider did not expose a more specific version. An initial longer request read project references but its code response was truncated. The successful guided session used short reviews, with the reviewed Python code run locally after each approval gate. Technical choices outside the plan were linear quartiles and UTF-8 CSV output.

The independent check rebuilt the changes directly from the raw rows using a separate implementation and matched all 31 changes in each comparison within 1e-10 percentage points. It also checked the counts and summary quantiles. The raw Parquet checksum matched the first data report.

To reproduce from the project root, run `python src/02_guided_analysis.py N` with `N` set to 1, 2, 3 and 4 in order. Run `python src/03_verify_guided_results.py` for the independent check. The analysis needs Python, DuckDB, pandas, NumPy and Matplotlib. The denominator reconciliation is in `src/01_check_denominator.sql`.
