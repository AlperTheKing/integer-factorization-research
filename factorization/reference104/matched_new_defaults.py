"""Compare four shipping defaults without the TIFA machine-trained table."""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
from matched_new_study import ARMS, COUNTS, bench, tune_study


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze', 'run', 'summary'))
    for name in ('baseline', 'new', 'out'):
        parser.add_argument(name, type=lambda s: Path(s).resolve())
    a = parser.parse_args()
    os.environ.update(RAYON_NUM_THREADS='1', SIQS_QUIET='1', OMP_NUM_THREADS='1')
    assert not any(k.startswith('SIQS_') and k != 'SIQS_QUIET' for k in os.environ)
    arms = {k:((a.baseline/(k+'-default') if k in ('stock','combined') else a.new/k), None)
            for k in ARMS if k != 'embedded'}
    original = json.loads((a.out/'matched_new-freeze.json').read_text())
    paths = {k:bench.sha(p) for k,(p,_) in arms.items()}
    assert all(paths[k] == original['programs'][k] for k in arms)
    manifest = a.out/'matched_new-inputs.tsv'
    profile = dict(programs=paths, panel=bench.sha(manifest), script=bench.sha(Path(__file__)),
                   policy='eight paired rotations of stock, combined, mainline and ruler; no tuning files in any arm; same inputs as primary study',
                   endpoint='all 132; predefined 96-104 and 100-104 subgroups')
    frozen = a.out/'matched_new-defaults-freeze.json'
    if a.action == 'freeze':
        with frozen.open('x') as f:
            json.dump(profile, f, indent=2)
            f.write('\n')
        return
    assert profile == json.loads(frozen.read_text())
    raw = a.out/'matched_new-defaults-cases.tsv.gz'
    if a.action == 'run':
        records,runs = tune_study.measure(bench.read_panel(manifest), arms, 'builtin')
        assert len(records) == 8*4*132
        with gzip.open(raw, 'xt') as f:
            w = csv.writer(f, delimiter='\t', lineterminator='\n')
            w.writerow(COUNTS.split())
            w.writerows(records)
        bench.write_table(a.out/'matched_new-defaults-runs.tsv', 'policy round slot engine verified fallbacks process_wall_ns', runs)
    else:
        with gzip.open(raw, 'rt') as f:
            records = [tuple(r[k] if k in ('policy','engine','seed','id') else int(r[k])
                            for k in COUNTS.split()) for r in csv.DictReader(f,delimiter='\t')]
        vals = tune_study.medians(records)
        result = [row for m in ('stock','mainline','ruler')
                  for row in tune_study.paired('builtin','general',m,'combined',vals)]
        bench.write_table(a.out/'matched_new-defaults-summary.tsv',
                          'stage policy bits inputs A B A_us B_us A_div_B lo95 hi95 B_wins',result)


if __name__ == '__main__':
    main()
