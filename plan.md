# Did the rural–urban food spending gap widen across Iran's provinces?

## Question and hypothesis

Did rural households' food budget share rise relative to urban households' in most Iranian provinces between the beginning and the end of Jalali years 1394–1403? Or was a widening gap concentrated in a few provinces?

Our hypothesis is that the rural-minus-urban gap widened in a majority of provinces. One possible reason is that households with tighter budgets may devote a larger share of their spending to essentials when under pressure. This dataset can test the spending pattern. Testing that mechanism or attributing changes to particular price shocks would require additional evidence.

The hypothesis is supported under the primary comparison if at least 16 of 31 provinces have a strictly positive change in the gap. If 15 or fewer do, the majority-widening hypothesis is unsupported. Zero changes count separately from narrowing. Keep all unrounded values for comparisons.

## Data and measure

Use the Farmaanaa household expenditure file, derived from the Statistical Center of Iran's Household Expenditure and Income Survey. The downloaded file has matching urban and rural food and total expenditure figures for all 31 provinces in each of the 10 years. Keep the national aggregate separate. See [the data dictionary](data/README.md).

For each province, year and residence type, compute **food budget share (%) = 100 × reported average expenditure on food and non-alcoholic beverages ÷ reported average gross total household expenditure**. Use only the top-level food category. Check the gross denominator against the published definitions and reconcile it to the top-level expenditure categories where possible. Record any discrepancies and seek approval for a plan change if the definition proves incompatible.

The share is a ratio of two published group averages. It describes the group's aggregate spending mix. The **gap (percentage points)** is rural share minus urban share. A positive change means that the rural-minus-urban difference increased, even if it remained below zero.

## Analysis

1. Match food and total rows by province code, Jalali year and residence. Check that the match is one-to-one and that each province-year has one urban and one rural share. Check for missing values, nonpositive totals and shares outside 0–100%.
2. For each province, average the annual gaps in **1394–1396** and in **1401–1403**. Subtract the early average from the late average. Three-year windows reduce the influence of a single endpoint year. Give each province one vote in the majority test.
3. Report the count of provinces that widened, narrowed or stayed unchanged, the median and interquartile range of their changes, and a table with all 31 provinces. Plot the annual median provincial gap with the interquartile range to show when shifts occurred. Report the separately published national series only as context.
4. Repeat the comparison using just 1394 and 1403 to check sensitivity to the endpoint windows. If the documentation supports a compatible net total, repeat with that denominator and label it separately. Keep the main definition fixed unless an incompatibility requires an approved change.

## Verification and reflection

- Start with a Plan-mode data report. Check three claims against the source, including the year range, matched province coverage and the definition of the food category or expenditure total.
- Run the same plan in a guided OpenCode session and an autonomous session. Save each run's outputs and document unprompted choices. In a fresh session, have OpenCode audit the scripts, joins, measures and interpretation. Record the model and version for each run.
- Independently verify the headline province count using the source rows and a spreadsheet or separately written calculation. Spot-check a province's urban and rural shares in both windows by hand and reconcile discrepancies to specific source rows or transformations.
- Record actual errors and audit findings in `mistakes.md`, including the evidence, what changed and whether the conclusion moved. Report the result as descriptive. Differences in budget shares alone do not measure changes in quantities purchased, food insecurity, or the causal effect of inflation or policy.
