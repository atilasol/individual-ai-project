"""Compare guided and autonomous CSV outputs without changing either run."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def load(folder, file):
    return pd.read_csv(folder / file, dtype={'location_code': str}, float_precision='round_trip')


def compare_file(guided, autonomous, file, keys, columns, expected_keys):
    left = load(guided, file)
    right = load(autonomous, file)
    joined = left.merge(right, on=keys, suffixes=('_guided', '_autonomous'), how='outer', validate='one_to_one', indicator=True)
    if len(joined) != expected_keys or not joined['_merge'].eq('both').all():
        raise ValueError(f'{file}: {joined["_merge"].value_counts()}')
    print(f'{file}: {len(joined)} matched keys')
    for column in columns:
        a = joined[f'{column}_guided']
        b = joined[f'{column}_autonomous']
        if pd.api.types.is_numeric_dtype(a) and not pd.api.types.is_bool_dtype(a):
            if not (np.isfinite(a).all() and np.isfinite(b).all()):
                raise ValueError(f'{file}: missing or non-finite {column}')
            print(f'  {column}: largest absolute difference {abs(a - b).max():.14g}')
        else:
            print(f'  {column}: {(a != b).sum()} differences')
    return joined


def summarize(joined):
    for run in ('guided', 'autonomous'):
        changes = joined[f'change_pp_{run}']
        counts = (int(changes.gt(0).sum()), int(changes.lt(0).sum()), int(changes.eq(0).sum()))
        q1, median, q3 = changes.quantile([.25, .5, .75], interpolation='linear')
        print(f'  {run}: widened/narrowed/unchanged={counts}; Q1/median/Q3={q1:.12g}, {median:.12g}, {q3:.12g}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--guided', type=Path, default=Path('results/guided'))
    parser.add_argument('--autonomous', type=Path, default=Path('results/autonomous'))
    args = parser.parse_args()
    for file in ('province_changes.csv', 'endpoint_province_changes.csv'):
        rows = compare_file(args.guided, args.autonomous, file, ['location_code'],
                            ['early_gap_pp', 'late_gap_pp', 'change_pp', 'direction'], 31)
        if set(rows['location_code']) != {f'{i:02}' for i in range(31)}:
            raise ValueError(f'{file}: unexpected province identifiers')
        summarize(rows)
    compare_file(args.guided, args.autonomous, 'annual_provincial_summary.csv', ['year'],
                 ['provinces', 'q1_gap_pp', 'median_gap_pp', 'q3_gap_pp'], 10)
    compare_file(args.guided, args.autonomous, 'national_context.csv', ['year'], ['gap_pp'], 10)

    guided_annual = load(args.guided.parents[1] / 'data/derived/guided', 'annual_gaps.csv')
    autonomous_annual = load(args.autonomous.parents[1] / 'data/derived/autonomous', 'provincial_annual_gaps.csv')
    keys = ['location_code', 'year']
    annual = guided_annual.loc[guided_annual['location_code'].ne('IR')].merge(
        autonomous_annual, on=keys, suffixes=('_guided', '_autonomous'), how='outer', validate='one_to_one', indicator=True)
    if len(annual) != 310 or not annual['_merge'].eq('both').all():
        raise ValueError(f'Provincial annual gaps: {annual["_merge"].value_counts()}')
    print(f'Provincial annual gaps: {len(annual)} matched keys')
    for column in ('urban_share_pct', 'rural_share_pct', 'gap_pp'):
        difference = (annual[f'{column}_guided'] - annual[f'{column}_autonomous']).abs()
        if not np.isfinite(difference).all():
            raise ValueError(f'Provincial annual gaps: non-finite difference for {column}')
        print(f'  {column}: largest absolute difference {difference.max():.14g}')
