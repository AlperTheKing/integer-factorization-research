"""Check the published valuation sample or replay it using the frozen holdout driver."""
import argparse
import csv
import json
from pathlib import Path
import shutil

import bench
import tune_study
import valuation_fast_holdout as holdout

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE/'valuation_fast-holdout-inputs.tsv'
FREEZE = HERE/'valuation_fast-holdout-freeze.json'


def verified_archive():
    frozen = json.loads(FREEZE.read_text())
    for name, source in [('harness_sha256', holdout), ('measure_sha256', tune_study),
                         ('bench_sha256', bench)]:
        if bench.sha(Path(source.__file__)) != frozen[name]:
            raise ValueError(f'changed frozen {name}')
    rows = bench.read_panel(ARCHIVE)
    bench.SEEDS = tuple(frozen['seeds'])
    sampled = bench.generated_cases()
    numbers = set()
    for row, (s,i,b,n,p,q) in zip(rows,sampled,strict=True):
        actual = [row[k] for k in bench.FIELDS]
        if actual != [str(s),str(i),str(b),f'{n:x}',f'{p:x}',f'{q:x}']:
            raise ValueError('archive differs from deterministic sample')
        numbers.add(n)
    for path in bench.STUDY.glob('**/*inputs*.tsv'):
        if path.resolve() == ARCHIVE.resolve():
            continue
        with path.open() as f:
            reader = csv.DictReader((r for r in f if not r.startswith('#')),delimiter='\t')
            if reader.fieldnames and 'n_hex' in reader.fieldnames:
                if any(int(r['n_hex'],16) in numbers for r in reader):
                    raise ValueError(f'archived product overlaps {path}')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command',required=True)
    sub.add_parser('check')
    replay = sub.add_parser('measure')
    for name in ('stock','merged','valuation','grid','probe','pari','prefix'):
        replay.add_argument(name,type=Path)
    args = parser.parse_args()
    rows = verified_archive()
    if args.command == 'check':
        print(f'{len(rows)} archived inputs match the frozen seeds and pass overlap checks')
        return
    def archived_panel(_args, _training, destination):
        new_freeze = Path(str(args.prefix)+'-freeze.json')
        if new_freeze.read_bytes() != FREEZE.read_bytes():
            raise ValueError('replay binaries, table or protocol differ from the original freeze')
        shutil.copyfile(ARCHIVE, destination)
        return rows
    tune_study.generate_holdout = archived_panel
    holdout.run(args)


if __name__ == '__main__':
    main()
