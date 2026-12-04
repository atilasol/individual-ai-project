# Did the rural–urban food budget gap widen across Iran’s provinces?

**Individual AI Project · 20595 Business Analytics · Bocconi University**\
**Atila Soleimanian · December 2026**

## Summary

The rural–urban food budget gap widened in **12 of Iran’s 31 provinces** and narrowed in **19** between Jalali years 1394–1396 and 1401–1403. The median provincial change was **−0.37 percentage points**. The result falls short of the prespecified majority threshold of 16 provinces. Comparing only the first and last survey years produced the same count, although eight provinces switched direction. The result is therefore more stable for the province count than for the classification of an individual province.

The guided and autonomous OpenCode runs agreed on the figures checked, and a separate calculation reproduced them from the raw data. The Critic Pair audit still found weaknesses that could cause the autonomous script to accept invalid inputs. Those weaknesses did not affect the results on the verified dataset.

## Research question and method

Did rural households’ food budget share rise relative to the urban share across most Iranian provinces? The initial hypothesis was that the gap would widen in a majority of provinces. One possible reason was that tighter budgets could lead households to devote more of their spending to essentials. The analysis tests the predicted pattern. The data do not identify the proposed mechanism.

The source is Farmaanaa’s release of survey-weighted aggregates derived from the Statistical Center of Iran’s Household Expenditure and Income Survey. The file contains 23,040 rows spanning Jalali years 1394–1403. It includes a complete panel of 310 province-years with urban and rural records for all 31 provinces. The input contains published group-level expenditure figures. [Dataset documentation](https://huggingface.co/datasets/Farmaanaa/iran_household_expenditure_hbs) · [Source file and revision](https://huggingface.co/datasets/Farmaanaa/iran_household_expenditure_hbs/blob/288d52e/hbs_expenditure.parquet)

I defined the food budget share as 100 times the reported annual average spending on food and non-alcoholic beverages divided by the reported annual average gross household expenditure for the same province, residence type, and year. The numerator uses the top-level food category so that food subcategories are counted once. The result is a ratio of two group averages. Gross expenditure includes imputed rent for owner-occupied housing, so the measure covers a broader spending budget than cash outlays alone. [Farmaanaa indicator definitions](https://huggingface.co/datasets/Farmaanaa/farmaanaa_data_spine/blob/main/indicators.csv)

The annual gap is the rural share minus the urban share, in percentage points. For each province, I subtracted the mean gap in 1394–1396 from the mean gap in 1401–1403. The three-year windows reduce the influence of any single survey year. Each province has one vote. I classified changes by their unrounded sign and used the prespecified threshold of at least 16 positive changes to evaluate the hypothesis. The separately published national aggregate provides context and was excluded from the provincial vote and quartiles.

## Results

| Comparison | Widened | Narrowed | Unchanged | Median change (pp) | Middle 50% of changes (pp) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1394–1396 average to 1401–1403 average | 12 | 19 | 0 | −0.37 | −1.22 to +1.83 |
| 1394 to 1403 only | 12 | 19 | 0 | −0.74 | −2.45 to +0.94 |

The median change was modest, but some provinces moved substantially. Hormozgan’s gap fell from **15.39 to 4.11 percentage points**, the largest narrowing at **−11.28 points**. Sistan and Baluchestan’s gap rose from **17.25 to 21.90 percentage points**, the largest widening at **+4.66 points**. The first-to-last-year comparison classified eight provinces differently from the primary comparison. The count was unchanged because four switched in each direction.

![Annual median provincial food budget gap and the middle 50% of provinces, Jalali years 1394–1403](iran_food_budget_gap.png)

*Figure 1. The line shows the median rural-minus-urban gap across 31 provinces each year. The shaded band shows the middle half of provincial gaps. It represents variation across provinces.*

The annual provincial median gap fell from **12.33 points** in 1394 to **10.30** in 1399 and ended at **11.30** in 1403. The separately published national gap was **14.99 points** in 1394 and **13.51** in 1403. These figures describe spending composition. Changes in relative prices, quantities purchased, or other budget categories could all change a food share. The analysis does not measure food insecurity or identify an effect of inflation or policy.

## How the results were verified

**Raw-data checks.** The first OpenCode Plan report made three claims about the year range and row count, the paired coverage, and the food and total row definitions. A separate SQL query checked them against the Parquet file. The raw province-year-residence key appears on multiple spending lines. Once the food and total rows were isolated, their keys matched one-to-one. The 640 eligible matches included 620 provincial urban or rural cells and 20 national urban or rural cells.

**Denominator check.** The reconciliation summed the 13 top-level expenditure categories in each provincial residence-year cell. The sum agreed with gross expenditure to within 0.01 rial in 616 of 620 cells, compared with 9 of 620 for net. The four gross discrepancies were small, with the largest at 0.004043% of gross, and their cause remains unverified. The analysis retained the published gross values. The conditional net sensitivity was skipped because a compatible net food numerator could not be established. The endpoint sensitivity was completed.

**Run comparison and raw recomputation.** The guided and autonomous runs agreed on all 310 provincial annual gaps, the province changes and classifications under both windows, and the annual and national summaries checked. A separate calculation selected columns by name and rebuilt the shares, gaps, and summaries directly from the raw file. It reproduced both runs’ figures within 10⁻¹⁰ percentage points.

**Student hand-check for Hamedan (province 13).** I used the raw food and gross spending figures to calculate the rural and urban food shares for each of the six window years. I subtracted the urban share from the rural share in each year and averaged the three annual gaps in each window. My early average for 1394–1396 was **13.1714 percentage points** and my late average for 1401–1403 was **12.3775 percentage points**. The late-minus-early change was **−0.7939 percentage points**. All three values matched the saved Hamedan row from both runs to four decimal places, confirming that Hamedan was correctly classified as narrowing.

## Reflection on OpenCode

All three workflows used OpenCode 2.2.5 with the course-approved DeepSeek V4.1 Flash Free model alias. OpenCode exposed the alias without a finer provider version. Codex coordinated the runs, reviewed and executed the guided code locally, and assisted with independent verification and drafting. The reflection below draws on the recorded errors, fixes, and checks in `mistakes.md`.

**Guided run.** OpenCode’s Plan recommendations were reviewed in stages before the local analysis code was run. The review caught decisions that could have changed the meaning of the result. OpenCode proposed dropping provinces with incomplete windows, which could have changed the voting population. The guided script required the full expected grid. OpenCode also suggested interpreting a larger signed gap as greater rural disadvantage. The report retains the descriptive definition because a spending-share gap by itself cannot establish welfare. Reviewing before execution was particularly useful for decisions a program can implement correctly even when the decision itself is inappropriate.

**Autonomous run.** A fresh Build session received the same source, plan, and denominator note. It generated and ran its own script without seeing the guided code or results. Its first coverage check treated the legitimate combined-residence rows as a failure. It also hit missing-column errors when the join changed column names and when a subset was taken before the food share existed. OpenCode recovered on its own by counting urban and rural rows explicitly, resolving the column names, and rebuilding the subsets after computing the shares. A later pass corrected the reported matched-row count. Autonomy worked well for faults that stopped execution or produced clear symptoms. I still needed evidence that a successful run had used the intended inputs and rules.

**Critic Pair audit.** A fresh read-only session reviewed both scripts and result sets against the plan. Tests on altered copies checked which critic findings held up. The autonomous script completed after an entire provincial survey year was removed. It also completed when both a food amount and its gross total were made negative, because the two negative numbers produced a plausible positive share. The guided script rejected both inputs. A separate fixture showed that the comparison script can print a mismatch while returning successfully. These failures explain why I would check the exact province-year-residence grid, reject invalid amounts before division, and use an explicit tolerance assertion when agreement is needed.

The critic also drew a wrong conclusion from its review copy. It reported missing charts and logs that were present in the full project. One proposed counterexample, a single missing rural gross value, also failed to produce the predicted silent error because the autonomous script stopped after pivoting. The audit was valuable because its claims were testable. The confirmed problems informed new input and scope checks in `AGENTS.md`, and both original runs were preserved as evidence.

## Conclusion

The median provincial rural-minus-urban gap stayed positive in every observed year, while the gap widened in fewer than half of provinces under the primary comparison. Agreement across the two runs and the raw-data recomputation supports the reported description for this source. In future work, I would review the measure and data checks before approving an autonomous run, then use an independent calculation and targeted failure tests before relying on its conclusions.

## Evidence in the project folder

| Evidence | Project file |
| --- | --- |
| Prespecified question, measure, windows and decision rule | `plan.md` |
| First Plan-mode data report and three source checks | `results/01_data_report_verification.md` |
| Denominator reconciliation | `results/guided/00_denominator.md` and `src/01_check_denominator.sql` |
| Full results for all 31 provinces and annual chart data | `results/guided/province_changes.csv`, `endpoint_province_changes.csv`, and `annual_provincial_summary.csv` in the same folder |
| Guided and autonomous prompts, outputs, and choices | `results/guided/opencode_session.json`, `results/autonomous/opencode_session.json`, and `results/autonomous/choices.md` |
| Cross-run comparison | `results/autonomous/comparison.md` and `comparison_checks.txt` in the same folder |
| Critic Pair, independent recomputation, and stress tests | `results/audit/verified_findings.md`, `raw_checks.txt`, and `edge_case_checks.txt` in the same folder |
| Confirmed errors, corrections, and prevention rules | `mistakes.md` and `AGENTS.md` |
