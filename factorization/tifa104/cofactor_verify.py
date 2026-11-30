"""Verify the released low-threshold row-rank data using prime factorizations alone."""
import argparse
import csv
import hashlib
from pathlib import Path
from cofactor_early import rank_counts
from cofactor_study import HERE, prime_columns, read_trace


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('prime_oracle', type=Path)
    a = p.parse_args()
    path = HERE / 'cofactor-low8.txt.gz'
    with (HERE / 'cofactor-early.tsv').open() as f:
        expected = {int(r['n_hex'], 16): r for r in csv.DictReader(f, delimiter='\t')
                    if r['threshold_drop'] == '8'}
    cases = read_trace(path)
    if len(cases) != 16 or {case.n for case in cases} != set(expected):
        raise ValueError('incorrect case list')
    columns = prime_columns(a.prime_oracle, (row.rough for case in cases for row in case.rows))
    total = 0
    for case in cases:
        distinct, rank = rank_counts(case, columns)
        claimed = expected[case.n]
        if (rank != distinct or rank != len(case.rows)
                or rank != int(claimed['exact_rank']) or rank != int(claimed['candidates'])):
            raise ValueError(f'incorrect rank for {case.n:x}')
        total += rank
    if total != 34065:
        raise ValueError('unexpected total rank')
    print(f'{len(cases)} full-rank matrices, {total} rows')
    print(f'Archive SHA-256 {hashlib.sha256(path.read_bytes()).hexdigest()}')


if __name__ == '__main__':
    main()
