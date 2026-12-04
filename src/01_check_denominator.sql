WITH decoded AS (
    SELECT *, json_extract_string(_d, '$."محل سکونت"') AS residence,
           json_extract_string(_d, '$."سطح"') AS category_level,
           json_extract_string(_d, '$."گروه هزینه"') AS spending_group,
           json_array_length(json_keys(_d)) AS dimension_count
    FROM read_parquet('data/raw/hbs_expenditure.parquet')
), groups AS (
    SELECT location_code, period, residence,
           count(*) FILTER (WHERE category_level = 'بخش COICOP') AS sections,
           count("hbs.expenditure_by_group") FILTER (WHERE category_level = 'بخش COICOP') AS nonnull_sections,
           count(DISTINCT spending_group) FILTER (WHERE category_level = 'بخش COICOP') AS unique_sections,
           sum("hbs.expenditure_by_group") FILTER (WHERE category_level = 'بخش COICOP') AS section_sum,
           count(*) FILTER (WHERE dimension_count = 1) AS total_rows,
           max("hbs.expenditure_gross") FILTER (WHERE dimension_count = 1) AS gross,
           max("hbs.expenditure_net") FILTER (WHERE dimension_count = 1) AS net
    FROM decoded
    GROUP BY location_code, period, residence
)
SELECT CASE WHEN location_code <> 'IR' AND residence <> 'کل'
            THEN 'primary provincial urban/rural' ELSE 'aggregate' END AS scope,
       count(*) AS groups, min(sections) AS min_sections, max(sections) AS max_sections,
       count(*) FILTER (WHERE sections <> nonnull_sections OR sections <> unique_sections OR total_rows <> 1) AS malformed_groups,
       count(*) FILTER (WHERE abs(section_sum - gross) <= 0.01) AS exact_gross_to_cent,
       count(*) FILTER (WHERE abs(section_sum - net) <= 0.01) AS exact_net_to_cent,
       max(abs(section_sum - gross)) AS max_gross_difference_irr,
       min(abs(section_sum - net)) AS min_net_difference_irr,
       max(abs(section_sum - net)) AS max_net_difference_irr,
       count(*) FILTER (WHERE gross > net) AS gross_exceeds_net
FROM groups GROUP BY 1 ORDER BY 1;
