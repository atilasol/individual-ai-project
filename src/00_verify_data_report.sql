-- Run from the project root using DuckDB. These queries check structure only.
CREATE TEMP VIEW source_rows AS
SELECT *,
       json_extract_string(_d, '$."محل سکونت"') AS residence,
       json_extract_string(_d, '$."سطح"') AS category_level,
       json_extract_string(_d, '$."گروه هزینه"') AS spending_group,
       json_array_length(json_keys(_d)) AS dimension_count
FROM read_parquet('data/raw/hbs_expenditure.parquet');

SELECT count(*) AS source_rows, count(DISTINCT period) AS years,
       min(period) AS first_year, max(period) AS last_year,
       list(DISTINCT period ORDER BY period) AS exact_years,
       count(DISTINCT location_code) FILTER (WHERE location_code <> 'IR') AS provinces
FROM source_rows;

WITH cell_counts AS (
    SELECT location_code, period, count(*) AS rows_per_location_year
    FROM source_rows
    GROUP BY location_code, period
)
SELECT count(*) AS location_year_keys, min(rows_per_location_year) AS min_rows,
       max(rows_per_location_year) AS max_rows,
       (SELECT list(DISTINCT residence ORDER BY residence) FROM source_rows) AS residence_labels
FROM cell_counts;

CREATE TEMP VIEW by_residence AS
SELECT location_code, period, residence,
       count(*) FILTER (WHERE category_level = 'بخش COICOP'
                         AND spending_group = 'خوراکی و آشامیدنی غیرالکلی') AS food_rows,
       count("hbs.expenditure_by_group") FILTER (WHERE category_level = 'بخش COICOP'
                         AND spending_group = 'خوراکی و آشامیدنی غیرالکلی') AS usable_food_rows,
       count(*) FILTER (WHERE dimension_count = 1) AS total_rows,
       count(*) FILTER (WHERE dimension_count = 1
                         AND "hbs.expenditure_gross" > 0) AS usable_gross_rows
FROM source_rows
WHERE location_code <> 'IR' AND residence IN ('شهری', 'روستایی')
GROUP BY location_code, period, residence;

WITH matched AS (
    SELECT location_code, period,
           count(*) FILTER (WHERE food_rows = 1 AND usable_food_rows = 1
                              AND total_rows = 1 AND usable_gross_rows = 1) AS valid_residences
    FROM by_residence
    GROUP BY location_code, period
)
SELECT period, count(*) AS observed_provinces,
       count(*) FILTER (WHERE valid_residences = 2) AS complete_provinces
FROM matched
GROUP BY period
ORDER BY period;

SELECT count(*) AS province_year_residence_keys,
       count(*) FILTER (WHERE food_rows = 1 AND usable_food_rows = 1
                         AND total_rows = 1 AND usable_gross_rows = 1) AS keys_with_unique_valid_rows
FROM by_residence;

SELECT residence, category_level, spending_group, "hbs.expenditure_by_group" AS category_amount,
       "hbs.expenditure_gross" AS gross, "hbs.expenditure_net" AS net
FROM source_rows
WHERE location_code = '00' AND period = '1394' AND residence IN ('شهری', 'روستایی')
  AND (dimension_count = 1 OR spending_group IN ('خوراکی و آشامیدنی غیرالکلی', 'گوشت'))
ORDER BY residence, category_level NULLS FIRST, spending_group;
