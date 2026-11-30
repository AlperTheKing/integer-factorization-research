"""Compare upstream, expanded and fixed-count scalar half-interval fills."""
import argparse
import collections
import concurrent.futures
import csv
import gzip
import io
import json
import os
import re
from pathlib import Path
import statistics
import subprocess
import time
from unittest.mock import patch

import bench
from ext_study import payload
from joint_holdout import GRID_SHA
import tune_study

HERE = Path(__file__).resolve().parent
SEEDS = (441817, 441823)
NAMES = ('stock052', 'expanded', 'fixed', 'power8', 'both')
PAIRS = [('expanded','fixed'), ('expanded','power8'), ('expanded','both'), ('stock052','expanded'),
         ('stock052','fixed'), ('stock052','power8'), ('stock052','both'), ('fixed','both'), ('power8','both')]
COLUMNS = 'policy round slot arm seed id bits fallback wall_ns cpu_ns'


def verify_output(rows, result):
    out = csv.DictReader(io.StringIO(result.stdout.decode()), delimiter='\t')
    for expected, actual in zip(rows, out, strict=True):
        if any(actual[k] != expected[k] for k in bench.FIELDS) or actual['fallback'] != '0':
            raise ValueError('factor or output mismatch')


def certify_panel(a, out):
    published = HERE / 'fill_runs-inputs.tsv'
    with patch.object(tune_study, 'SEEDS', SEEDS), patch.object(bench, 'SEEDS', SEEDS):
        if published.exists() and published.resolve() != out.resolve():
            rows = bench.read_panel(published)
            regenerated = [[str(s),str(i),str(w),f'{n:x}',f'{p:x}',f'{q:x}']
                           for s,i,w,n,p,q in bench.generated_cases()]
            if [[r[k] for k in bench.FIELDS] for r in rows] != regenerated:
                raise ValueError('archived panel differs from frozen generator')
            with out.open('xb') as f:
                f.write(published.read_bytes())
            return rows
        return tune_study.generate_holdout(a, set(), out)


def batch_measure(panel, arms, env):
    records = []
    rotations = [NAMES[i:]+NAMES[:i] for i in range(len(NAMES))]
    for r, order in enumerate(rotations+[o[::-1] for o in rotations]):
        rows = list(reversed(panel)) if r % 2 else panel[:]
        shift = r*47 % len(rows)
        rows = rows[shift:] + rows[:shift]
        for workers in ((6, 1) if r % 2 else (1, 6)):
            shards = [rows[j::workers] for j in range(workers)]
            data = [payload(s).encode() for s in shards]
            for slot, name in enumerate(order):
                start = time.monotonic_ns()
                with concurrent.futures.ThreadPoolExecutor(workers) as pool:
                    fut = [pool.submit(subprocess.run, [arms[name]], input=d, capture_output=True,
                                       timeout=60, check=True, env=env) for d in data]
                    results = [f.result() for f in fut]
                elapsed = time.monotonic_ns() - start
                for shard, result in zip(shards, results, strict=True):
                    verify_output(shard, result)
                records.append([r, slot, name, workers, len(rows), elapsed])
    return records


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in (*NAMES, 'checked', 'grid', 'pari', 'prefix'):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    def out(suffix):
        return Path(f'{a.prefix}-{suffix}')
    arms = {k:getattr(a,k).resolve(strict=True) for k in NAMES}
    if a.grid.name != 'siqs.tuning' or bench.sha(a.grid) != GRID_SHA:
        raise ValueError('expected the frozen tuned grid')
    files = [*arms.values(), a.checked, a.grid, a.pari, Path(__file__), HERE/'fill_runs.rs',
             HERE/'fill_runs_build.py', Path(bench.__file__), Path(tune_study.__file__)]
    # The two drivers named 'service' may have different contents.
    pins = {k:bench.sha(path) for k,path in zip([*NAMES,'oracle','grid','pari','study','rust','builder','bench','measure'],files,strict=True)}
    freeze = dict(seeds=SEEDS, metrics='ratio of means of per-input wall medians, paired width-stratified 95% bootstrap',
                  primary='expanded/fixed, expanded/power8, expanded/both at 72-104 bits; unadjusted paired intervals', secondary=PAIRS[3:],
                  scalar='five rotations and their reversals; one thread, shared balanced hint and grid',
                  batches='ten counterbalanced orders for 132 numbers, fresh one or six workers',
                  memory='four fresh-process Darwin high-water marks per arm, separately from timed calls', sha256=pins)
    with out('freeze.json').open('x') as f:
        json.dump(freeze,f,indent=2)
        f.write('\n')
    panel = certify_panel(a, out('inputs.tsv'))
    env = dict(os.environ, TIFA_TUNING_DIR=str(a.grid.resolve().parent), OMP_NUM_THREADS='1')
    proc = subprocess.run([a.checked.resolve()], input=payload(panel).encode(), capture_output=True,
                          check=True, env=env, timeout=90)
    verify_output(panel, proc)
    counts = collections.Counter()
    total = 0
    for line in proc.stderr.decode().splitlines():
        tag, sign, width = line.split()
        if tag != 'MATCH':
            raise ValueError(line)
        counts[int(sign)>0] += 1
        total += int(width)
    if min(counts[True],counts[False]) == 0: raise ValueError('missing signed halves')
    bench.write_table(out('oracle.tsv'),'inputs positive_halves negative_halves exact_score_bytes',
                      [[len(panel),counts[True],counts[False],total]])
    cases,runs = tune_study.measure(panel, {k:(v,a.grid) for k,v in arms.items()}, 'balanced')
    if len(cases) != 50*132 or any(row[7] for row in cases): raise ValueError('invalid complete calls')
    with gzip.open(out('cases.tsv.gz'),'xt') as f:
        w = csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(COLUMNS.split())
        w.writerows(cases)
    bench.write_table(out('runs.tsv'),'policy round slot arm verified fallbacks elapsed_ns',runs)
    values = tune_study.medians(cases)
    summaries = [next(tune_study.paired('holdout','balanced',left,right,values))
                 for left,right in PAIRS]
    bench.write_table(out('summary.tsv'),'stage policy bits inputs control candidate control_us candidate_us ratio low high wins',summaries)
    batches = batch_measure(panel,arms,env)
    bench.write_table(out('batches.tsv'),'round slot arm workers verified wall_ns',batches)
    grouped = {(k,w):statistics.median(r[-1] for r in batches if r[2:4] == [k,w]) for k in arms for w in [1,6]}
    bench.write_table(out('throughput.tsv'),'arm workers median_ms inputs_per_s stock_div_arm self_1w_div_arm',
                      [[k,w,f'{v/1e6:.3f}',f'{132e9/v:.1f}',f'{grouped["stock052",w]/v:.5f}',
                        f'{grouped[k,1]/v:.5f}'] for (k,w),v in grouped.items()])
    memory = []
    for rep in range(4):
        for k in list(arms)[rep:] + list(arms)[:rep]:
            proc = subprocess.run(['/usr/bin/time', '-l', arms[k]], input=payload(panel).encode(),
                                  capture_output=True, check=True, env=env, timeout=60)
            verify_output(panel, proc)
            peak = re.search(rb'^\s*(\d+)\s+maximum resident set size',proc.stderr,re.MULTILINE)
            if not peak: raise ValueError('Darwin peak RSS unavailable')
            memory.append([rep,k,len(panel),int(peak.group(1))])
    bench.write_table(out('rss.tsv'),'round arm verified peak_bytes',memory)
    if any(bench.sha(p) != digest for p,digest in zip(files,pins.values(),strict=True)):
        raise ValueError('pinned dependency changed')


if __name__=='__main__':
    main()
