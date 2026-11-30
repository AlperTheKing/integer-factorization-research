"""Compare one and six fresh processes across width-routed and fixed factoring services."""
import argparse
import csv
from collections import defaultdict
import json
import math
import os
from pathlib import Path
import random
import statistics
import subprocess
import time

import hybrid_range_study as h

ENGINES=('combined','mainline','embedded','hybrid')
ROUNDS=8

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['freeze','measure','summary'])
    p.add_argument('build',type=lambda s:Path(s).resolve());p.add_argument('out',type=lambda s:Path(s).resolve())
    a=p.parse_args();out=a.out
    manifests=h.table(out/'hybrid_range-inputs.tsv')
    panel=[r for r in manifests if r['id']=='0']
    assert len(panel)==30 and all(sum(int(r['bits'])==w for r in panel)==3 for w in h.TEST)
    bsource=h.table(out/'hybrid_range-training-widths.tsv')
    weights={int(r['bits']):min(float(r[k]) for k in h.ARMS) for r in bsource}
    cost={}
    for w in h.TEST:
        lo=max(bit for bit in weights if bit<=w);hi=min(bit for bit in weights if bit>=w)
        f=(w-lo)/(hi-lo) if hi>lo else 0
        cost[w]=math.exp(math.log(weights[lo])*(1-f)+math.log(weights[hi])*f)
    freeze=out/'hybrid_range-batch-freeze.json'
    meta=dict(arms=ENGINES,rounds=ROUNDS,panel='id 0 of each seed and width',counts=[1,6],load='longest predicted jobs first to least-loaded shard, common training lookup for all engines, rotate order inside ties',
              cost_us=cost,source=h.bench.sha(Path(__file__)),policy=h.bench.sha(out/'hybrid_range-route.cfg'),
              binaries={k:h.bench.sha(a.build/(k+'.dylib')) for k in h.ARMS},runner=h.bench.sha(a.build/'runner'))
    if a.action=='freeze':
        with freeze.open('x') as f:json.dump(meta,f,indent=2);f.write('\n')
        return
    assert json.loads(freeze.read_text())==json.loads(json.dumps(meta))
    if a.action=='summary':
        runs=h.table(out/'hybrid_range-batch-runs.tsv')
        values={(int(r['rep']),r['arm'],int(r['workers'])):int(r['wall_ns']) for r in runs}
        records=[]
        def interval(x,y,scale=1):
            xx=[values[r,*x] for r in range(ROUNDS)] if x else [scale]*ROUNDS
            yy=[values[r,*y] for r in range(ROUNDS)]
            mid=statistics.median(xx)/statistics.median(yy)
            rng=random.Random(552103);reps=[]
            for _ in range(4000):
                inds=rng.choices(range(ROUNDS),k=ROUNDS)
                reps.append(statistics.median(xx[i] for i in inds)/statistics.median(yy[i] for i in inds))
            reps.sort()
            return mid,reps[100],reps[3899]
        for name in ENGINES:
            for workers in (1,6):
                est,lo,hi=interval(None,(name,workers),30e9)
                records.append(dict(metric='inputs_per_second',arm=name,workers=workers,estimate=est,low95=lo,high95=hi))
                est,lo,hi=interval((name,workers),('hybrid',workers))
                records.append(dict(metric='hybrid_over_fixed_speed',arm=name,workers=workers,estimate=est,low95=lo,high95=hi))
            est,lo,hi=interval((name,1),(name,6))
            records.append(dict(metric='six_over_one_speed',arm=name,workers=6,estimate=est,low95=lo,high95=hi))
        h.write(out/'hybrid_range-batch-summary.tsv',records);return
    routes=h.get_routes(a);env=dict(os.environ,OMP_NUM_THREADS='1',TIFA_TUNING_DIR=str(a.build/'empty'))
    raw=[];stats=[];shard_data=[]
    for rep in range(ROUNDS):
        rotated=list(ENGINES[rep//2:]+ENGINES[:rep//2])
        if rep%2:rotated.reverse()
        for workers in ((1,6) if rep%2==0 else (6,1)):
            for slot,engine in enumerate(rotated):
                cfg=out/'hybrid_range-route.cfg' if engine=='hybrid' else a.build/'direct.cfg'
                cmd=[a.build/'runner',a.build,engine,cfg]
                start=time.perf_counter_ns()
                seq=panel[:];random.Random(551019+rep).shuffle(seq)
                seq.sort(key=lambda r:cost[int(r['bits'])],reverse=True)
                shards=[[] for _ in range(workers)]; loads=[0.]*workers
                for row in seq:
                    j=min(range(workers),key=loads.__getitem__);shards[j].append(row);loads[j]+=cost[int(row['bits'])]
                procs=[]
                for sh in shards:
                    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
                    proc.stdin.write(''.join(r['n_hex']+'\n' for r in sh).encode())
                    proc.stdin.close();proc.stdin=None;procs.append(proc)
                outputs=[proc.communicate() for proc in procs]
                ns=time.perf_counter_ns()-start
                for j,(sh,proc,(text,err)) in enumerate(zip(shards,procs,outputs,strict=True)):
                    assert proc.returncode==0 and not err
                    lines=list(csv.DictReader(text.decode().splitlines(),fieldnames=h.SERVICE,delimiter='\t'))
                    for expected,row in zip(sh,lines,strict=True):
                        assert all(row[k]==expected[k] for k in ('n_hex','p_hex','q_hex'))
                        assert row['route']==(h.routed(int(expected['bits']),routes) if engine=='hybrid' else engine)
                        raw.append(dict(rep=rep,arm=engine,workers=workers,shard=j,bits=expected['bits'],**row))
                    shard_data.append(dict(rep=rep,arm=engine,workers=workers,shard=j,count=len(sh),predicted_us=round(loads[j],1),sum_kernel_ns=sum(int(r['wall_ns']) for r in lines)))
                stats.append(dict(rep=rep,slot=slot,arm=engine,workers=workers,count=len(panel),wall_ns=ns))
        print('round',rep+1,flush=True)
    h.write(out/'hybrid_range-batch-runs.tsv',stats)
    h.write(out/'hybrid_range-batch-shards.tsv',shard_data)
    h.write(out/'hybrid_range-batch-factors.tsv.gz',raw)

if __name__=='__main__':main()
