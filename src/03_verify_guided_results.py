from pathlib import Path
from statistics import median, quantiles
import csv
import json

import duckdb


root = Path.cwd()
raw = duckdb.read_parquet(str(root / 'data/raw/hbs_expenditure.parquet')).fetchall()
food, gross = {}, {}
for province, _, year, dims, section, total, _ in raw:
    dim = json.loads(dims)
    residence = dim.get('محل سکونت')
    if province == 'IR' or residence not in ('شهری', 'روستایی'):
        continue
    key = province, int(year), residence
    if dim.get('سطح') == 'بخش COICOP' and dim.get('گروه هزینه') == 'خوراکی و آشامیدنی غیرالکلی':
        assert key not in food
        food[key] = section
    if set(dim) == {'محل سکونت'}:
        assert key not in gross
        gross[key] = total

assert len(food) == 620 and food.keys() == gross.keys()
provinces = sorted({key[0] for key in food})


def gap(province, year):
    rural = (province, year, 'روستایی')
    urban = (province, year, 'شهری')
    return 100 * (food[rural] / gross[rural] - food[urban] / gross[urban])


def check(early, late, table, column, summary):
    changes = {p: (sum(gap(p, y) for y in late) / len(late)
                   - sum(gap(p, y) for y in early) / len(early)) for p in provinces}
    results = root / 'results/guided'
    with (results / table).open(encoding='utf-8-sig', newline='') as stream:
        records = list(csv.DictReader(stream))
    assert len(records) == len(changes)
    for row in records:
        assert abs(float(row[column]) - changes.pop(row['location_code'])) < 1e-10
    assert not changes
    values = [float(row[column]) for row in records]
    counts = tuple(sum(test(value) for value in values)
                   for test in (lambda x: x > 0, lambda x: x < 0, lambda x: x == 0))
    with (results / summary).open(encoding='utf-8-sig', newline='') as stream:
        row, = csv.DictReader(stream)
    assert counts == tuple(int(row[key]) for key in ('widened', 'narrowed', 'unchanged'))
    q1, med, q3 = quantiles(values, n=4, method='inclusive')
    for key, expected in [('q1_change_pp', q1), ('median_change_pp', med),
                          ('q3_change_pp', q3), ('iqr_change_pp', q3 - q1)]:
        assert abs(expected - float(row[key])) < 1e-10
    assert (row['majority_widened'] == 'True') == (counts[0] >= 16)
    print(summary, counts, 'median:', median(values))


check(range(1394, 1397), range(1401, 1404), 'province_changes.csv', 'change_pp', 'primary_summary.csv')
check([1394], [1403], 'endpoint_province_changes.csv', 'change_pp', 'endpoint_summary.csv')
