# Data source and dictionary

The local raw file is `raw/hbs_expenditure.parquet`, downloaded unchanged from [Farmaanaa's Iran Household Expenditure dataset](https://huggingface.co/datasets/Farmaanaa/iran_household_expenditure_hbs) at [revision `288d52e`](https://huggingface.co/datasets/Farmaanaa/iran_household_expenditure_hbs/blob/288d52e/hbs_expenditure.parquet). Farmaanaa publishes survey-weighted aggregates derived from the Statistical Center of Iran's Household Expenditure and Income Survey.

| Column | Meaning | Unit or encoding |
| --- | --- | --- |
| `location_code` | Province identifier or national aggregate | Text. Preserve leading zeros. `IR` is the country aggregate. |
| `location_name` | Province or country name | Persian text |
| `period` | Survey year | Jalali year, stored as text |
| `_d` | Residence and, for category rows, the classification level and spending group | JSON object stored as text |
| `hbs.expenditure_by_group` | Reported annual average household spending for the category | Iranian rial per household per year |
| `hbs.expenditure_gross` | Reported gross annual average household expenditure | Iranian rial per household per year |
| `hbs.expenditure_net` | Reported net annual average household expenditure | Iranian rial per household per year |

The residence key `محل سکونت` uses `شهری` for urban, `روستایی` for rural, and `کل` for combined. Match the top-level food and non-alcoholic beverages row using level `بخش COICOP` and group `خوراکی و آشامیدنی غیرالکلی`. Total rows carry the residence key alone. The layout puts category values and aggregate totals on separate rows, so blanks in the other indicator columns are expected. The publisher's description establishes the source and units. Confirm the exact components of gross and net totals before interpreting their difference.

Before analysis, the downloaded file was checked locally. It contains 23,040 rows and covers Jalali years 1394–1403. All 310 province-years have one usable food row and one usable total row for each of urban and rural residence. The country aggregate also has both residence groups for all 10 years.
