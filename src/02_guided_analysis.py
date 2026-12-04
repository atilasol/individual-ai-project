"""Run one reviewed stage from the project root: python src/02_guided_analysis.py STEP."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd


DERIVED = Path('data/derived/guided')
RESULTS = Path('results/guided')
YEARS = range(1394, 1404)
PROVINCES = [f'{code:02}' for code in range(31)]
KEY = ['location_code', 'year', 'residence']
RESIDENCE = {'شهری': 'urban', 'روستایی': 'rural'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return pd.read_csv(path, dtype={'location_code': str}, float_precision='round_trip')


def save(frame, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding='utf-8-sig')
    print(f'Saved {len(frame)} rows to {path}')


def match_food_and_totals():
    import duckdb

    raw = duckdb.read_parquet('data/raw/hbs_expenditure.parquet').df()
    dim = raw['_d'].map(json.loads)
    raw['residence'] = dim.map(lambda x: RESIDENCE.get(x.get('محل سکونت')))
    raw['year'] = raw['period'].astype(int)
    food_mask = dim.map(lambda x: x.get('سطح') == 'بخش COICOP'
                        and x.get('گروه هزینه') == 'خوراکی و آشامیدنی غیرالکلی')
    total_mask = dim.map(lambda x: set(x) == {'محل سکونت'})
    urban_rural = raw['residence'].notna()
    food = raw.loc[urban_rural & food_mask, KEY + ['location_name', 'hbs.expenditure_by_group']]
    totals = raw.loc[urban_rural & total_mask, KEY + ['hbs.expenditure_gross']]
    print(f'{len(raw)} raw rows -> {urban_rural.sum()} urban/rural rows -> '
          f'{len(food)} top-level food rows and {len(totals)} totals')
    shares = food.merge(totals, on=KEY, how='outer', validate='one_to_one', indicator=True)
    print(f'One-to-one outer join produced {len(shares)} rows: {shares["_merge"].value_counts().to_dict()}')
    require(shares['_merge'].eq('both').all(), 'Food or total rows are unmatched')
    expected = pd.MultiIndex.from_product([PROVINCES + ['IR'], YEARS, ['urban', 'rural']], names=KEY)
    matched = shares.set_index(KEY).sort_index()
    require(matched.index.equals(expected.sort_values()), 'Unexpected location, year or residence coverage')
    food_value = 'hbs.expenditure_by_group'
    gross_value = 'hbs.expenditure_gross'
    require(np.isfinite(shares[[food_value, gross_value]]).to_numpy().all(), 'Missing or non-finite amounts')
    require(shares[gross_value].gt(0).all(), 'Gross totals must be positive')
    shares['food_share_pct'] = 100 * shares[food_value] / shares[gross_value]
    require(shares['food_share_pct'].between(0, 100).all(), 'Food shares must be within 0–100%')
    names = shares.groupby(['location_code', 'year'])['location_name'].nunique(dropna=False)
    require(names.eq(1).all() and shares['location_name'].notna().all(), 'Inconsistent location names')
    annual = shares.pivot(index=['location_code', 'location_name', 'year'],
                          columns='residence', values='food_share_pct').reset_index()
    annual = annual.rename(columns={'urban': 'urban_share_pct', 'rural': 'rural_share_pct'})
    annual['gap_pp'] = annual['rural_share_pct'] - annual['urban_share_pct']
    annual = annual[['location_code', 'location_name', 'year', 'urban_share_pct', 'rural_share_pct', 'gap_pp']]
    print(f'{len(shares)} residence shares -> {len(annual)} paired annual gaps, including 10 national rows')
    save(shares.drop(columns='_merge').sort_values(KEY), DERIVED / 'food_shares.csv')
    save(annual.sort_values(['location_code', 'year']), DERIVED / 'annual_gaps.csv')


def panel():
    annual = read(DERIVED / 'annual_gaps.csv')
    provinces = annual.loc[annual['location_code'].ne('IR')]
    national = annual.loc[annual['location_code'].eq('IR')]
    expected = pd.MultiIndex.from_product([PROVINCES, YEARS], names=['location_code', 'year'])
    require(provinces.set_index(['location_code', 'year']).sort_index().index.equals(expected),
            'Incomplete or duplicated provincial annual keys')
    require(sorted(national['year']) == list(YEARS), 'Missing or duplicated national context years')
    require(np.isfinite(annual['gap_pp']).all(), 'Annual gaps must be finite')
    print(f'{len(annual)} annual rows -> {len(provinces)} provincial rows and {len(national)} national context rows')
    return provinces, national


def comparison(provinces, early, late):
    keys = ['location_code', 'location_name']
    windows = []
    for label, years in [('early', early), ('late', late)]:
        selected = provinces.loc[provinces['year'].isin(years)]
        grouped = selected.groupby(keys, sort=True)['gap_pp']
        require(len(grouped) == 31 and grouped.size().eq(len(years)).all(), f'Incomplete {label} window')
        print(f'{len(provinces)} provincial rows -> {len(selected)} in {label} window -> {len(grouped)} province means')
        windows.append(grouped.mean().rename(f'{label}_gap_pp').reset_index())
    merged = windows[0].merge(windows[1], on=keys, how='outer', validate='one_to_one', indicator=True)
    require(len(merged) == 31 and merged['_merge'].eq('both').all(), 'Window comparison does not match all 31 provinces')
    print(f'Matched {len(merged)} province window pairs')
    merged['change_pp'] = merged['late_gap_pp'] - merged['early_gap_pp']
    merged['direction'] = np.select([merged['change_pp'].gt(0), merged['change_pp'].lt(0)],
                                    ['widened', 'narrowed'], default='unchanged')
    return merged.drop(columns='_merge').sort_values('location_code')


def primary_windows():
    provinces, _ = panel()
    changes = comparison(provinces, range(1394, 1397), range(1401, 1404))
    save(changes, RESULTS / 'province_changes.csv')


def summary(changes):
    require(sorted(changes['location_code']) == PROVINCES, 'Expected exactly 31 province changes')
    q1, median, q3 = changes['change_pp'].quantile([.25, .5, .75], interpolation='linear')
    widened = int(changes['change_pp'].gt(0).sum())
    narrowed = int(changes['change_pp'].lt(0).sum())
    unchanged = int(changes['change_pp'].eq(0).sum())
    require(widened + narrowed + unchanged == 31, 'Cannot classify all province changes')
    return pd.DataFrame([{'provinces': 31, 'widened': widened, 'narrowed': narrowed,
                          'unchanged': unchanged, 'q1_change_pp': q1, 'median_change_pp': median,
                          'q3_change_pp': q3, 'iqr_change_pp': q3 - q1, 'majority_widened': widened >= 16}])


def report_main_results():
    import matplotlib

    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    provinces, national = panel()
    changes = read(RESULTS / 'province_changes.csv')
    save(summary(changes), RESULTS / 'primary_summary.csv')
    annual = provinces.groupby('year', sort=True)['gap_pp'].agg(
        provinces='size', q1_gap_pp=lambda x: x.quantile(.25, interpolation='linear'),
        median_gap_pp='median', q3_gap_pp=lambda x: x.quantile(.75, interpolation='linear')).reset_index()
    print(f'{len(provinces)} provincial rows -> {len(annual)} annual distributions')
    save(annual, RESULTS / 'annual_provincial_summary.csv')
    save(national.sort_values('year'), RESULTS / 'national_context.csv')

    fig, ax = plt.subplots(figsize=(8, 4.5), layout='constrained')
    ax.fill_between(annual['year'], annual['q1_gap_pp'], annual['q3_gap_pp'],
                    color='#9ecae1', alpha=.65, label='Middle 50% of provinces (IQR)')
    ax.plot(annual['year'], annual['median_gap_pp'], marker='o', color='#174d77', label='Province median')
    ax.axhline(0, color='#707070', linewidth=.8, linestyle='--')
    ax.set(title='Urban–rural food budget gap across Iran’s provinces', xlabel='Jalali survey year',
           ylabel='Rural minus urban (percentage points)', xticks=list(YEARS))
    ax.legend(loc='best', frameon=False)
    ax.spines[['top', 'right']].set_visible(False)
    fig.savefig(RESULTS / 'annual_provincial_gap.png', dpi=170)
    plt.close(fig)


def check_endpoints():
    provinces, _ = panel()
    changes = comparison(provinces, [1394], [1403])
    save(changes, RESULTS / 'endpoint_province_changes.csv')
    save(summary(changes), RESULTS / 'endpoint_summary.csv')
    print('Net sensitivity skipped: compatible net food numerator unavailable.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', type=int, choices=(1, 2, 3, 4))
    steps = (match_food_and_totals, primary_windows, report_main_results, check_endpoints)
    steps[parser.parse_args().step - 1]()
