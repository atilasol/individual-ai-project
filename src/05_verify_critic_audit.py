"""Recompute both published runs from the raw rows, without importing either analysis."""

from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import median, quantiles
import csv
import hashlib
import json
import math

import duckdb


ROOT = Path.cwd()
SOURCE = ROOT / 'data/raw/hbs_expenditure.parquet'
YEARS = tuple(range(1394, 1404))
CODES = tuple(f'{n:02}' for n in range(31))
RESIDENCES = ('شهری', 'روستایی')
TOL = 1e-10


def near(actual, expected):
    assert math.isclose(float(actual), float(expected), rel_tol=0, abs_tol=TOL), (actual, expected)


def records(folder, name, keys):
    with (ROOT / 'results' / folder / name).open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    keyed = {tuple(row[key] for key in keys): row for row in rows}
    assert len(keyed) == len(rows), (folder, name, 'duplicate keys')
    return keyed


def window_changes(gaps, early_years, late_years):
    values = {}
    for code in CODES:
        early = sum(gaps[code, y] for y in early_years) / len(early_years)
        late = sum(gaps[code, y] for y in late_years) / len(late_years)
        values[code] = early, late, late - early
    return values


def compare_windows(folder, name, summary_name, expected):
    actual = records(folder, name, ['location_code'])
    assert set(actual) == {(code,) for code in CODES}
    direction_counts = defaultdict(int)
    for code, (early, late, change) in expected.items():
        row = actual[code,]
        for field, value in [('early_gap_pp', early), ('late_gap_pp', late), ('change_pp', change)]:
            near(row[field], value)
        direction = 'widened' if change > 0 else 'narrowed' if change < 0 else 'unchanged'
        assert row['direction'] == direction, (folder, name, code, row['direction'], direction)
        direction_counts[direction] += 1
    summary, = records(folder, summary_name, []).values()
    assert int(summary['provinces']) == len(CODES)
    for direction in ('widened', 'narrowed', 'unchanged'):
        assert int(summary[direction]) == direction_counts[direction]
    q1, med, q3 = quantiles([float(row[2]) for row in expected.values()], n=4, method='inclusive')
    for field, expected_value in [('q1_change_pp', q1), ('median_change_pp', med),
                                  ('q3_change_pp', q3), ('iqr_change_pp', q3 - q1)]:
        near(summary[field], expected_value)
    majority = summary.get('majority_widened', summary.get('majority_widening_supported'))
    assert majority in ('True', 'False') and (majority == 'True') == (direction_counts['widened'] >= 16)
    print(f'{folder}/{summary_name}: 31 province rows, {dict(direction_counts)}, median={med:.12g}')


def main():
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    assert digest == 'd0b6a338397f7ff9368ae6836437d00e3a276fee4c2491eed051e06cbd49742c'
    raw = duckdb.read_parquet(str(SOURCE)).project(
        'location_code, location_name, period, _d, "hbs.expenditure_by_group", '
        '"hbs.expenditure_gross", "hbs.expenditure_net"'
    ).fetchall()
    assert len(raw) == 23040
    food, gross, net = {}, {}, {}
    sections = defaultdict(dict)
    for code, _, year, metadata, expenditure, gross_total, net_total in raw:
        d = json.loads(metadata)
        residence = d['محل سکونت']
        if residence not in RESIDENCES:
            continue
        key = code, int(year), residence
        if d.get('سطح') == 'بخش COICOP':
            group = d['گروه هزینه']
            assert group not in sections[key]
            sections[key][group] = Decimal(str(expenditure))
            if group == 'خوراکی و آشامیدنی غیرالکلی':
                assert key not in food
                food[key] = Decimal(str(expenditure))
        if set(d) == {'محل سکونت'}:
            assert key not in gross
            gross[key] = Decimal(str(gross_total))
            net[key] = Decimal(str(net_total))
    expected_keys = {(code, year, residence) for code in CODES + ('IR',) for year in YEARS for residence in RESIDENCES}
    assert expected_keys == set(gross) == set(net) == set(food) == set(sections)
    assert all(len(sections[k]) == 13 and 0 <= food[k] <= gross[k] and gross[k] > 0 for k in expected_keys)
    provincial_keys = {k for k in expected_keys if k[0] != 'IR'}
    difference = {k: abs(sum(sections[k].values()) - gross[k]) for k in provincial_keys}
    gross_exact = sum(v <= Decimal('.01') for v in difference.values())
    net_exact = sum(abs(sum(sections[k].values()) - net[k]) <= Decimal('.01') for k in provincial_keys)
    print(f'Raw SHA-256: {digest}; eligible raw groups: {len(expected_keys)}')
    print(f'Gross reconciliation: {gross_exact}/620 within 0.01 IRR; net: {net_exact}/620; '
          f'maximum absolute gross difference: {max(100*difference[k]/gross[k] for k in provincial_keys):.9f}%')
    def share(code, year, residence):
        return 100 * food[code, year, residence] / gross[code, year, residence]
    gaps = {(code, year): share(code, year, 'روستایی') - share(code, year, 'شهری')
            for code in CODES + ('IR',) for year in YEARS}
    primary = window_changes(gaps, (1394, 1395, 1396), (1401, 1402, 1403))
    endpoint = window_changes(gaps, (1394,), (1403,))
    for folder in ('guided', 'autonomous'):
        compare_windows(folder, 'province_changes.csv', 'primary_summary.csv', primary)
        compare_windows(folder, 'endpoint_province_changes.csv', 'endpoint_summary.csv', endpoint)
        annual = records(folder, 'annual_provincial_summary.csv', ['year'])
        national = records(folder, 'national_context.csv', ['year'])
        assert set(annual) == set(national) == {(str(y),) for y in YEARS}
        for year in YEARS:
            row = annual[str(year),]
            assert int(row['provinces']) == len(CODES)
            values = [float(gaps[code, year]) for code in CODES]
            q1, med, q3 = quantiles(values, n=4, method='inclusive')
            for key, expected in [('q1_gap_pp', q1), ('median_gap_pp', med), ('q3_gap_pp', q3)]:
                near(row[key], expected)
            for field, expected in [('gap_pp', gaps['IR', year]), ('urban_share_pct', share('IR', year, 'شهری')),
                                    ('rural_share_pct', share('IR', year, 'روستایی'))]:
                near(national[str(year),][field], expected)
        print(f'{folder}: annual provincial quartiles and national shares verified for {len(YEARS)} years')
    for year in (1394, 1395, 1396, 1401, 1402, 1403):
        rural, urban = ('00', year, 'روستایی'), ('00', year, 'شهری')
        print(f'Markazi 00 / {year}: rural {food[rural]}/{gross[rural]} IRR = {share(*rural):.9f}%; '
              f'urban {food[urban]}/{gross[urban]} IRR = {share(*urban):.9f}%; gap {gaps["00", year]:.9f} pp')
    print(f'Markazi early {primary["00"][0]:.9f}; late {primary["00"][1]:.9f}; change {primary["00"][2]:.9f} pp')


if __name__ == '__main__':
    main()
