# Guided analysis denominator check

Gross total expenditure is the primary denominator in `plan.md`. Farmaanaa's [indicator registry](https://huggingface.co/datasets/Farmaanaa/farmaanaa_data_spine/blob/main/indicators.csv) defines these spending series as survey-weighted annual means in Iranian rial per household. Its instructions say to sum only the top-level COICOP groups to obtain the total and to exclude food subgroups from that sum. The [Statistical Center of Iran yearbook](https://irandataportal.syr.edu/wp-content/uploads/Household-Expenditure-and-Income-1.pdf#page=4) distinguishes gross expenditure from net expenditure by whether proceeds from sales of used goods have been deducted. Gross spending is a broad expenditure measure that includes imputed housing rent, so the resulting share is defined against that broader budget.

The reconciliation script (`src/01_check_denominator.sql`) checked the downloaded Parquet. Each of the 620 provincial urban or rural groups has 13 distinct, nonmissing top-level categories and one total row. Summed groups match gross to within 0.01 rial in 616 cases and net in 9 cases. Gross exceeds net in 611 groups. In the four exceptions below the category sum is lower than published gross. The largest absolute discrepancy is 0.0041% of gross, rounded upward. Its source is unverified, so the analysis retains the published gross values.

| Province code | Jalali year | Residence | Section sum minus gross (IRR) | Absolute difference (% of gross) |
| --- | ---: | --- | ---: | ---: |
| 04 | 1401 | Urban | -1,351.79 | 0.000125 |
| 12 | 1401 | Urban | -4,082.65 | 0.000357 |
| 28 | 1402 | Urban | -1,494.30 | 0.000095 |
| 30 | 1402 | Urban | -87,789.00 | 0.004043 |

Skip the conditional net-denominator sensitivity in `plan.md`. The file supplies only the gross-compatible food line. Dividing it by an expenditure total net of sales would mix definitions rather than estimate a consistent net food share. Keep the prespecified gross denominator for both the main windows and the single-year endpoint sensitivity.
