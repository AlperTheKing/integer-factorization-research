"""Freeze and run the single three-arm tuned valuation holdout."""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
import tempfile

import bench
import tune_study as study

HERE = Path(__file__).resolve().parent
SEEDS = (110419, 110421)


def run(a):
    official = json.loads((HERE/'tune-freeze.json').read_text())['sha256']
    table = a.grid.resolve()
    programs = {k: getattr(a,k).resolve() for k in ('stock', 'merged', 'valuation')}
    arms = {k: (v, table) for k,v in programs.items()}
    pins = {k: bench.sha(v) for k,v in programs.items()}
    if (table.name != 'siqs.tuning' or bench.sha(table) != official['grid'] or
        pins['stock'] != official['stock_balanced'] or pins['merged'] != official['fast_balanced']):
        raise ValueError('need the frozen balanced controls and official grid')
    out = lambda suffix: Path(str(a.prefix)+'-'+suffix)
    if any(out(s).exists() for s in ('freeze.json','inputs.tsv','runs.tsv','cases.tsv.gz','summary.tsv')):
        raise FileExistsError('pass an unused prefix')
    env = dict(os.environ, TIFA_TUNING_DIR=str(table.parent), OMP_NUM_THREADS='1')
    probe = subprocess.run([a.probe.resolve(),'grid'], env=env,
                           check=True,capture_output=True,text=True)
    expected = [r for r in (HERE/'tune-probe.tsv').read_text().splitlines() if r.startswith('grid\t')]
    if len(expected) != 33 or expected != probe.stdout.splitlines():
        raise ValueError('unexpected effective 72–104 bit parameters')
    with tempfile.TemporaryDirectory() as temp:
        audit = Path(temp)/'audit.dylib'
        subprocess.run(['clang','-O2','-dynamiclib',HERE/'valuation_fast_table.c',
                        '-o',audit], check=True)
        for label, exe in programs.items():
            proc = subprocess.run([exe], input=bench.DEV.read_bytes(),
                env=dict(env,DYLD_INSERT_LIBRARIES=str(audit)),check=True,capture_output=True)
            opened = [Path(line[11:]).resolve() for line in proc.stderr.decode().splitlines()
                      if line.startswith('SIQS_TABLE ')]
            if not opened or set(opened) != {table}:
                raise ValueError((label, 'service did not open precisely the specified SIQS table', opened))
    freeze = dict(seeds=SEEDS, primary='merged/valuation, all 132 inputs',
        secondary='stock/valuation, all 132 inputs', metric='ratio of means of within-input wall medians',
        uncertainty='paired width-stratified input bootstrap, 4000 samples, 95% interval',
        passes='six permutations of stock, merged, valuation; each occupies each slot twice',
        hash=pins, grid_sha256=official['grid'], runtime_grid_probe_widths=len(expected),
        verified_grid_read_by=list(programs), policy='balanced, one thread',
        harness_sha256=bench.sha(Path(__file__)), measure_sha256=bench.sha(Path(study.__file__)),
        bench_sha256=bench.sha(Path(bench.__file__)))
    with out('freeze.json').open('x') as f:
        json.dump(freeze,f,indent=2)
        f.write('\n')
    study.SEEDS = SEEDS
    panel = study.generate_holdout(a, set(), out('inputs.tsv'))
    cases, runs = study.measure(panel, arms, 'balanced')
    if len(cases) != 3*6*132 or any(bench.sha(programs[k]) != pins[k] for k in pins) or bench.sha(table) != official['grid']:
        raise ValueError('incomplete or mutated run')
    with gzip.open(out('cases.tsv.gz'), 'xt') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow('policy round slot arm seed id bits fallback wall_ns cpu_ns'.split())
        w.writerows(cases)
    bench.write_table(out('runs.tsv'),'policy round slot arm verified fallback elapsed_ns',runs)
    medians = study.medians(cases)
    comparisons = []
    for control in ('merged', 'stock'):
        comparison = study.paired('holdout','balanced',control,'valuation',medians)
        comparisons.append(next(comparison))
    bench.write_table(out('summary.tsv'),
        'stage policy bits inputs control candidate control_us candidate_us ratio ci_low ci_high candidate_wins',
        comparisons)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('stock','merged','valuation','grid','probe','pari','prefix'):
        parser.add_argument(key,type=Path)
    run(parser.parse_args())
