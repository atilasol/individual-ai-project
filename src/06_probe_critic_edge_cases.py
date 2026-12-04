"""Test the original analysis and comparison scripts with scratch fixtures."""

import argparse
import csv
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import mkdtemp

import duckdb


QUERIES = {
    'negative_pair': '''
        SELECT * REPLACE (
            CASE WHEN location_code = '00' AND period = '1399'
                 AND json_extract_string(_d, '$."محل سکونت"') = 'روستایی'
                 AND json_extract_string(_d, '$."سطح"') = 'بخش COICOP'
                 AND json_extract_string(_d, '$."گروه هزینه"') = 'خوراکی و آشامیدنی غیرالکلی'
                 THEN -"hbs.expenditure_by_group" ELSE "hbs.expenditure_by_group" END
                     AS "hbs.expenditure_by_group",
            CASE WHEN location_code = '00' AND period = '1399'
                 AND json_extract_string(_d, '$."محل سکونت"') = 'روستایی'
                 AND json_array_length(json_keys(_d)) = 1
                 THEN -"hbs.expenditure_gross" ELSE "hbs.expenditure_gross" END
                     AS "hbs.expenditure_gross"
        ) FROM baseline''',
    'missing_middle_year': "SELECT * FROM baseline WHERE period <> '1399' OR location_code = 'IR'",
    'unpadded_province_ids': '''
        SELECT * REPLACE (CASE WHEN location_code = 'IR' THEN location_code
            ELSE cast(cast(location_code AS INTEGER) AS VARCHAR) END AS location_code)
        FROM baseline''',
    'one_missing_gross': '''
        SELECT * REPLACE (
            CASE WHEN location_code = '00' AND period = '1403'
                 AND json_extract_string(_d, '$."محل سکونت"') = 'روستایی'
                 AND json_array_length(json_keys(_d)) = 1
                 THEN NULL ELSE "hbs.expenditure_gross" END AS "hbs.expenditure_gross"
        ) FROM baseline''',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scratch', required=True, type=Path, help='Pre-existing directory for disposable inputs and outputs')
    args = parser.parse_args()
    project = Path.cwd()
    root = Path(mkdtemp(prefix='critic-fixtures-', dir=args.scratch.resolve()))
    source = project / 'data/raw/hbs_expenditure.parquet'
    db = duckdb.connect()
    db.read_parquet(str(source)).create_view('baseline')
    for label, query in QUERIES.items():
        trial = root / label
        fixture = trial / 'data/raw/hbs_expenditure.parquet'
        fixture.parent.mkdir(parents=True)
        db.sql(query).write_parquet(str(fixture))
        for name, script, extra in [('guided', '02_guided_analysis.py', ['1']),
                                    ('autonomous', '01_autonomous_analysis.py', [])]:
            result = subprocess.run([sys.executable, '-X', 'utf8', str(project / 'src' / script), *extra],
                                    cwd=trial, capture_output=True, encoding='utf-8', timeout=45)
            lines = [line for line in (result.stdout + result.stderr).splitlines()
                     if any(term in line for term in ('Error:', 'FATAL:', 'Nonpositive gross',
                                                      'Negative food', 'Province-year gap rows:', 'DONE.'))]
            print(f'{label} / {name}: exit {result.returncode}')
            for line in lines:
                print(' ', line)
            if name == 'autonomous' and result.returncode == 0:
                csv_path = trial / 'results/autonomous/annual_provincial_summary.csv'
                with csv_path.open(encoding='utf-8-sig', newline='') as stream:
                    print('  Saved provincial annual summary years:', [r['year'] for r in csv.DictReader(stream)])
                if label == 'unpadded_province_ids':
                    with (trial / 'results/autonomous/province_changes.csv').open(encoding='utf-8-sig', newline='') as stream:
                        codes = {r['location_code'] for r in csv.DictReader(stream)}
                    print('  Code 0 written:', '0' in codes, '; expected code 00 written:', '00' in codes)
        print()

    # One deliberately different estimate shows whether the reporter enforces parity.
    comparer = runpy.run_path(str(project / 'src/04_compare_runs.py'))['compare_file']
    for label, amount in [('left', 1), ('right', 2)]:
        folder = root / label
        folder.mkdir()
        with (folder / 'example.csv').open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['location_code', 'change_pp'])
            writer.writerow(['00', amount])
    print('comparison_report_only: deliberate 1 pp difference')
    comparer(root / 'left', root / 'right', 'example.csv', ['location_code'], ['change_pp'], 1)
    print('  Comparison returned normally after reporting the difference.')


if __name__ == '__main__':
    main()
