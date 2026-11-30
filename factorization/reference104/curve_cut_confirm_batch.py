"""Measure complete independent-number throughput and process memory at 96 bits."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import tempfile
import time

from curve_cut_confirm import ORDERS, SEEDS, dest, validate
from hybrid_shape_build import digest
from hybrid_shape_study import GRID_SHA, read, write

CONDITIONS = dict(G=('combined',1), S=('short',1), V=('combined',6), Z=('short',6))
ROUNDS = 8


def query(a, batch, arm):
    with tempfile.TemporaryFile() as src, tempfile.TemporaryFile() as dst:
        src.write(''.join(r['n_hex']+'\n' for r in batch).encode())
        src.seek(0)
        p = subprocess.Popen([a.build/'runner', a.build, arm, a.build/'direct.cfg'],
                             env=dict(os.environ,OMP_NUM_THREADS='1',TIFA_TUNING_DIR=str(a.grid.parent)),
                             stdin=src,stdout=dst,stderr=subprocess.PIPE)
        _, status, usage = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
        errors = p.stderr.read()
        p.stderr.close()
        if p.returncode or errors:
            raise RuntimeError((p.returncode,errors))
        dst.seek(0)
        return dst.read().decode().splitlines(), usage.ru_maxrss


def measure(a, records):
    times, work = [], []
    for rep in range(ROUNDS):
        permutation = random.Random(1038413 + rep).sample(records, len(records))
        for slot, name in enumerate(ORDERS[rep % len(ORDERS)]):
            arm, workers = CONDITIONS[name]
            start = time.perf_counter_ns()
            groups = [permutation[i::workers] for i in range(workers)]
            if workers == 1:
                result = [query(a,groups[0], arm)]
            else:
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    result = list(pool.map(lambda g: query(a,g,arm), groups))
            elapsed = time.perf_counter_ns() - start
            times.append(dict(round=rep,slot=slot,arm=arm,workers=workers,batch_ns=elapsed))
            for j,(g,(lines,rss)) in enumerate(zip(groups,result,strict=True)):
                for r, line in zip(g,lines,strict=True):
                    validate(line,r,arm)
                verified = hashlib.sha256(''.join('\t'.join(line.split()[:1]+line.split()[2:4])+'\n'
                                                   for line in lines).encode()).hexdigest()
                work.append(dict(round=rep,slot=slot,arm=arm,workers=workers,shard=j,n=len(g),
                                 rss_bytes=rss,verified_n_p_q_sha256=verified))
    assert sum(r['n'] for r in work)==512*ROUNDS*len(CONDITIONS)
    for suffix,rows in [('batch-times.tsv',times),('batch-shards.tsv',work)]:
        write(dest(a.out,suffix),rows[0],rows)


def summary(a):
    times = {(r['arm'],int(r['workers']),int(r['round'])):int(r['batch_ns'])
             for r in read(dest(a.out,'batch-times.tsv'))}
    rows = []
    for label,x,y in [
            ('general_over_short_1',('combined',1),('short',1)),
            ('general_over_short_6',('combined',6),('short',6)),
            ('scaling_general',('combined',1),('combined',6)),
            ('scaling_short',('short',1),('short',6))]:
        def compute(arm, ids):
            return statistics.median(times[*arm,i] for i in ids)
        rounds = list(range(ROUNDS))
        a_ns,b_ns = compute(x,rounds),compute(y,rounds)
        rng = random.Random(1038427)
        boot = []
        for _ in range(4000):
            ids = rng.choices(rounds,k=ROUNDS)
            boot.append(compute(x,ids)/compute(y,ids))
        boot.sort()
        rows.append(dict(metric=label,reference_per_s=f'{512e9/a_ns:.3f}',candidate_per_s=f'{512e9/b_ns:.3f}',
                         ratio=f'{a_ns/b_ns:.6f}',lo95=f'{boot[100]:.6f}',hi95=f'{boot[3899]:.6f}'))
    write(dest(a.out,'batch-summary.tsv'),rows[0],rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase',choices=('freeze','measure','summary'))
    for k in ('build','grid','out'):
        p.add_argument(k,type=lambda s:Path(s).resolve())
    a = p.parse_args()
    assert digest(a.grid)==GRID_SHA
    rows=read(dest(a.out,'inputs.tsv'))
    assert len(rows)==512 and set(int(r['seed']) for r in rows)==set(SEEDS)
    pin=dict(rounds=ROUNDS,conditions=CONDITIONS,orders=ORDERS,scope='all 512 shuffled each round; stride partition; one or six fresh processes; fixed services; full child setup exit and verification in timed process; parent audits after clock',
             source=digest(Path(__file__)),shared=digest(Path(__file__).with_name('curve_cut_confirm.py')),manifest=digest(dest(a.out,'inputs.tsv')),grid=GRID_SHA,
             binaries={f:digest(a.build/f) for f in ('runner','combined.dylib','short.dylib')})
    if a.phase=='freeze':
        dest(a.out,'batch-freeze.json').write_text(json.dumps(pin,indent=2)+'\n')
        return
    assert json.loads(dest(a.out,'batch-freeze.json').read_text())==json.loads(json.dumps(pin))
    if a.phase=='measure':measure(a,rows)
    else:summary(a)


if __name__=='__main__':
    main()
