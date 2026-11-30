"""Freeze, run and check a one-thread comparison of five public factoring services."""

import argparse
import csv
import gzip
import io
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
TIFA = HERE.parent / 'tifa104'
sys.path.insert(0, str(TIFA))
import bench
from joint_holdout import GRID_SHA
import tune_study
from matched_new_build import PIN, SDIST

SEEDS = (548903, 548923)
ARMS = ('stock', 'combined', 'mainline', 'embedded', 'ruler')
COUNTS = 'policy round slot engine seed id bits fallback wall_ns cpu_ns'


def resident(exe, panel, grid):
    data = io.StringIO()
    writer = csv.DictWriter(data, fieldnames=bench.FIELDS, delimiter='\t', lineterminator='\n')
    writer.writeheader()
    writer.writerows(panel)
    env = dict(os.environ, OMP_NUM_THREADS='1', TIFA_TUNING_DIR=str(grid.parent))
    run = subprocess.run(['/usr/bin/time', '-l', exe], input=data.getvalue(), text=True,
                         capture_output=True, env=env, check=True, timeout=90)
    rows = list(csv.DictReader(io.StringIO(run.stdout), delimiter='\t'))
    assert len(rows) == len(panel)
    for got, expected in zip(rows, panel, strict=True):
        assert all(got[k] == expected[k] for k in bench.FIELDS)
    rss = re.search(r'^\s*(\d+)\s+maximum resident set size\s*$', run.stderr, re.M)
    if rss is None:
        raise ValueError('macOS process peak RSS missing')
    return int(rss[1]), sum(int(r['fallback']) for r in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['freeze', 'run', 'summary', 'rss'])
    for k in ('baseline', 'new', 'embedded', 'grid', 'pari', 'out'):
        parser.add_argument(k, type=lambda x: Path(x).resolve())
    a = parser.parse_args()
    os.environ.update(RAYON_NUM_THREADS='1', SIQS_QUIET='1', OMP_NUM_THREADS='1')
    assert not any(k.startswith('SIQS_') and k != 'SIQS_QUIET' for k in os.environ)
    dest = lambda name: a.out / ('matched_new-' + name)
    services = {'stock': a.baseline/'stock-default', 'combined': a.baseline/'combined-default',
                'mainline': a.new/'mainline', 'embedded': a.embedded, 'ruler': a.new/'ruler'}
    binaries = {name: bench.sha(path) for name, path in services.items()}
    updated = json.loads((TIFA/'combined_batch100-freeze.json').read_text())['services']
    assert all(binaries[name] == updated[name + '-default'] for name in ('stock', 'combined'))
    assert binaries['embedded'] == json.loads((TIFA/'msiqs-freeze.json').read_text())['programs']['gmp']
    assert bench.sha(a.grid) == GRID_SHA
    identity = dict(seeds=list(SEEDS), bits='72 through 104, four per width', programs=binaries,
        grid=GRID_SHA, msiqs_commit=PIN, ruler_sdist_sha256=SDIST,
        study_sha256=bench.sha(Path(__file__)), build_sha256=bench.sha(HERE/'matched_new_build.py'),
        bridge_sha256=bench.sha(HERE/'matched_new.rs'), measure_sha256=bench.sha(Path(tune_study.__file__)),
        order='five rotations plus five reversed rotations of stock, combined, mainline, embedded, ruler',
        endpoints='complete verified general-interface latency vs combined, all 132; prespecified 96-104 and 100-104 also reported',
        controls='one software thread, RAYON_NUM_THREADS=1, SIQS_QUIET=1, no SIMD feature or compiler vectorization for factor kernels, input-specific work and FLINT on miss charged')
    if a.action == 'freeze':
        a.out.mkdir()
        with dest('freeze.json').open('x') as stream:
            json.dump(identity, stream, indent=2)
            stream.write('\n')
        saved = HERE/'matched_new-inputs.tsv'
        with patch.object(tune_study, 'SEEDS', SEEDS), patch.object(bench, 'SEEDS', SEEDS):
            if saved.exists() and saved.resolve() != dest('inputs.tsv'):
                expected = [[str(s),str(i),str(w),f'{n:x}',f'{p:x}',f'{q:x}']
                            for s,i,w,n,p,q in bench.generated_cases()]
                assert [[r[k] for k in bench.FIELDS] for r in bench.read_panel(saved)] == expected
                dest('inputs.tsv').write_bytes(saved.read_bytes())
            else:
                tune_study.generate_holdout(a, set(), dest('inputs.tsv'))
        return
    assert identity == json.loads(dest('freeze.json').read_text())
    panel = bench.read_panel(dest('inputs.tsv'))
    if a.action == 'run':
        arms = {m:(services[m], a.grid if m in ('stock', 'combined') else None) for m in ARMS}
        cases, runs = tune_study.measure(panel, arms, 'general')
        assert len(cases) == 10 * len(ARMS) * len(panel)
        with gzip.open(dest('cases.tsv.gz'), 'xt') as stream:
            writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
            writer.writerow(COUNTS.split())
            writer.writerows(cases)
        bench.write_table(dest('runs.tsv'), 'policy round slot engine verified fallbacks process_wall_ns', runs)
    elif a.action == 'rss':
        records = []
        for i in range(4):
            for m in ARMS if i % 2 == 0 else ARMS[::-1]:
                peak, fallbacks = resident(services[m], panel, a.grid)
                records.append((m, i, peak, fallbacks))
        bench.write_table(dest('rss.tsv'), 'engine replicate peak_rss_bytes fallbacks', records)
    else:
        with gzip.open(dest('cases.tsv.gz'), 'rt') as stream:
            rows = [tuple(r[k] if k in ('policy', 'engine', 'seed', 'id') else int(r[k])
                          for k in COUNTS.split()) for r in csv.DictReader(stream, delimiter='\t')]
        vals = tune_study.medians(rows)
        comparisons = []
        for m in ('stock', 'mainline', 'embedded', 'ruler'):
            comparisons.extend(tune_study.paired('whole', 'general', m, 'combined', vals))
        comparisons.extend(tune_study.paired('editions', 'general', 'mainline', 'embedded', vals))
        bench.write_table(dest('summary.tsv'), 'stage policy bits inputs A B A_us B_us A_div_B lo95 hi95 B_wins',
                          comparisons)
        by_width = [(w, *[f'{statistics.mean(v for k,v in vals[m].items() if k[-1] == w):.3f}'
                         for m in ARMS]) for w in range(72, 105)]
        bench.write_table(dest('widths.tsv'), 'bits ' + ' '.join(ARMS), by_width)


if __name__ == '__main__':
    main()
