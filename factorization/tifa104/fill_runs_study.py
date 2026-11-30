"""Compare upstream, expanded and fixed-count scalar half-interval fills."""
import argparse
import collections
import concurrent.futures
import csv
import gzip
import io
import json
import os
from pathlib import Path
import statistics
import subprocess
import time
from unittest.mock import patch

import bench
from ext_study import payload
from joint_holdout import GRID_SHA
from memory import run as peak_rss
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


def certify_panel(a, out, seeds, archive_name):
    published = HERE / archive_name
    with patch.object(tune_study, 'SEEDS', seeds), patch.object(bench, 'SEEDS', seeds):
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
    names = tuple(arms)
    rotations = [names[i:]+names[:i] for i in range(len(names))]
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


def memory_measure(panel, arms, env, out):
    rows = []
    data = payload(panel).encode()
    with patch.dict(os.environ, env):
        for rep in range(4):
            for k in list(arms)[rep:] + list(arms)[:rep]:
                rows.append([rep,k,len(panel),peak_rss(arms[k],data,panel)])
    bench.write_table(out('rss.tsv'),'round arm verified peak_bytes',rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--default-drivers', nargs=5, type=Path, help='also measure all five same-order arms with the general input hint')
    p.add_argument('--root-product', action='store_true', help='use the independent root-product experiment')
    p.add_argument('--rss-only', action='store_true', help='measure memory for already frozen binaries and archived inputs')
    p.add_argument('services', nargs=5, type=Path, metavar='SERVICE')
    for name in ('checked', 'grid', 'pari', 'prefix'):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    def out(suffix):
        return Path(f'{a.prefix}-{suffix}')
    if a.root_product:
        names = ('stock052', 'expanded', 'power8', 'root', 'root_power8')
        seeds = (442237, 442259)
        pairs = [('expanded','power8'), ('expanded','root'), ('expanded','root_power8'),
                 ('power8','root_power8'), ('root','root_power8'),
                 ('stock052','expanded'), ('stock052','power8'), ('stock052','root'), ('stock052','root_power8')]
        archived = 'root_product-inputs.tsv'
    else:
        names, seeds, pairs, archived = NAMES, SEEDS, PAIRS, 'fill_runs-inputs.tsv'
    arms = {k:v.resolve(strict=True) for k,v in zip(names,a.services,strict=True)}
    if a.grid.name != 'siqs.tuning' or bench.sha(a.grid) != GRID_SHA:
        raise ValueError('expected the frozen tuned grid')
    files = [*arms.values(), a.checked, a.grid, a.pari, Path(__file__), HERE/'fill_runs.rs',
             HERE/'fill_runs_build.py', Path(bench.__file__), Path(tune_study.__file__)]
    # The two drivers named 'service' may have different contents.
    pins = {k:bench.sha(path) for k,path in zip([*names,'oracle','grid','pari','study','rust','builder','bench','measure'],files,strict=True)}
    env = dict(os.environ, TIFA_TUNING_DIR=str(a.grid.resolve().parent), OMP_NUM_THREADS='1')
    if a.rss_only:
        reference = json.loads(out('freeze.json').read_text())
        if any(reference['sha256'][k] != pins[k] for k in (*names,'grid')) or tuple(reference['seeds']) != seeds:
            raise ValueError('RSS requires the original executables, grid and seeds')
        panel = bench.read_panel(out('inputs.tsv'))
        with patch.object(bench, 'SEEDS', seeds):
            expected = [f'{n:x}' for _,_,_,n,_,_ in bench.generated_cases()]
        if [r['n_hex'] for r in panel] != expected:
            raise ValueError('RSS inputs differ from the frozen seeds')
        memory_measure(panel,arms,env,out)
        return
    default = {name:path.resolve(strict=True) for name,path in zip(names,a.default_drivers or [])}
    default_pins = {name:bench.sha(path) for name,path in default.items()}
    freeze = dict(seeds=seeds, metrics='ratio of means of per-input wall medians, paired width-stratified 95% bootstrap',
                  primary=pairs[:3], secondary=pairs[3:], intervals='unadjusted',
                  scalar='five rotations and their reversals; one thread, shared balanced hint and grid',
                  batches='ten counterbalanced orders for 132 numbers, fresh one or six workers',
                  memory='four fresh-process Darwin high-water marks per arm, separately from timed calls', sha256=pins, default_sha256=default_pins)
    with out('freeze.json').open('x') as f:
        json.dump(freeze,f,indent=2)
        f.write('\n')
    panel = certify_panel(a, out('inputs.tsv'), seeds, archived)
    if not a.root_product:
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
    policies = [('balanced', arms)]
    if default:
        policies.append(('default', default))
    for policy, programs in policies:
        prefix = '' if policy == 'balanced' else 'default-'
        cases,runs = tune_study.measure(panel, {k:(v,a.grid) for k,v in programs.items()}, policy)
        if len(cases) != 50*132 or any(row[7] for row in cases): raise ValueError('invalid complete calls')
        with gzip.open(out(prefix+'cases.tsv.gz'),'xt') as f:
            w = csv.writer(f,delimiter='\t',lineterminator='\n')
            w.writerow(COLUMNS.split())
            w.writerows(cases)
        bench.write_table(out(prefix+'runs.tsv'),'policy round slot arm verified fallbacks elapsed_ns',runs)
        values = tune_study.medians(cases)
        summaries = [next(tune_study.paired('holdout',policy,left,right,values)) for left,right in pairs]
        bench.write_table(out(prefix+'summary.tsv'),'stage policy bits inputs control candidate control_us candidate_us ratio low high wins',summaries)
    batches = batch_measure(panel,arms,env)
    bench.write_table(out('batches.tsv'),'round slot arm workers verified wall_ns',batches)
    grouped = {(k,w):statistics.median(r[-1] for r in batches if r[2:4] == [k,w]) for k in arms for w in [1,6]}
    bench.write_table(out('throughput.tsv'),'arm workers median_ms inputs_per_s stock_div_arm self_1w_div_arm',
                      [[k,w,f'{v/1e6:.3f}',f'{132e9/v:.1f}',f'{grouped["stock052",w]/v:.5f}',
                        f'{grouped[k,1]/v:.5f}'] for (k,w),v in grouped.items()])
    memory_measure(panel,arms,env,out)
    if any(bench.sha(path) != default_pins[k] for k,path in default.items()) or any(
        bench.sha(p) != digest for p,digest in zip(files,pins.values(),strict=True)):
        raise ValueError('pinned dependency changed')


if __name__=='__main__':
    main()
