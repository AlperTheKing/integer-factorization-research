"""Complete one- and six-process batches for the fixed 156-bit route and all three controls."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
import random
import statistics
import subprocess
import time
from pathlib import Path

import sieve_dispatch as study

ROUNDS=8

def shards(panel,workers,weights,rep):
    queue=panel[:]
    random.Random(815419+rep).shuffle(queue)
    queue.sort(key=lambda r:weights[int(r['bits'])],reverse=True)
    out=[[] for _ in range(workers)];load=[0.0]*workers
    for r in queue:
        j=min(range(workers),key=load.__getitem__)
        out[j].append(r);load[j]+=weights[int(r['bits'])]
    return out,load

def launch(a,arm,group):
    data=''.join(r['n_hex']+'\n' for r in group)
    p=subprocess.run(study.command(a,'runner',arm),input=data,text=True,capture_output=True,check=True,env=study.env(a))
    assert not p.stderr
    return p.stdout.splitlines()

def measures(a,panel,weights):
    factors=[];runs=[];worker_data=[]
    for rep in range(ROUNDS):
        order=study.ARMS[rep//2:]+study.ARMS[:rep//2]
        if rep%2:order=order[::-1]
        for workers in ((1,6) if rep%2==0 else (6,1)):
            for slot,arm in enumerate(order):
                then=time.perf_counter_ns()
                batches,loads=shards(panel,workers,weights,rep)
                if workers==1:outputs=[launch(a,arm,batches[0])]
                else:
                    with ThreadPoolExecutor(max_workers=workers) as pool:
                        pending=[pool.submit(launch,a,arm,sh) for sh in batches]
                        outputs=[p.result() for p in pending]
                ns=time.perf_counter_ns()-then
                for j,(group,result) in enumerate(zip(batches,outputs,strict=True)):
                    parsed=[study.parse(line,r,arm) for r,line in zip(group,result,strict=True)]
                    for r,row in zip(group,parsed,strict=True):
                        factors.append(dict(rep=rep,workers=workers,arm=arm,shard=j,bits=r['bits'],**row))
                    worker_data.append(dict(rep=rep,workers=workers,arm=arm,shard=j,inputs=len(group),predicted_us=round(loads[j],3),
                                            in_service_ns=sum(int(r['wall_ns']) for r in parsed)))
                runs.append(dict(rep=rep,workers=workers,slot=slot,arm=arm,inputs=len(panel),wall_ns=ns))
        print('completed batch round',rep+1,flush=True)
    study.write(study.path(a,'batch-factors.tsv.gz'),factors)
    study.write(study.path(a,'batch-shards.tsv'),worker_data)
    study.write(study.path(a,'batch-runs.tsv'),runs)

def summarize(a):
    rows=study.table(study.path(a,'batch-runs.tsv'))
    costs={(int(r['rep']),r['arm'],int(r['workers'])):int(r['wall_ns']) for r in rows}
    assert len(costs)==ROUNDS*8
    def interval(arm,workers,reference=None,other=None):
        denom=[costs[i,arm,workers] for i in range(ROUNDS)]
        numer=[32e9]*ROUNDS if reference is None else [costs[i,reference,other] for i in range(ROUNDS)]
        val=statistics.median(numer)/statistics.median(denom)
        rng=random.Random(815411);reps=[]
        for _ in range(4000):
            keys=rng.choices(range(ROUNDS),k=ROUNDS)
            reps.append(statistics.median(numer[i] for i in keys)/statistics.median(denom[i] for i in keys))
        reps.sort();return val,reps[100],reps[3899]
    records=[]
    for arm in study.ARMS:
        for workers in (1,6):
            v,lo,hi=interval(arm,workers)
            records.append(dict(metric='inputs_per_s',arm=arm,workers=workers,value=v,low95=lo,high95=hi))
            v,lo,hi=interval('hybrid',workers,arm,workers)
            records.append(dict(metric='hybrid_over_fixed_speed',arm=arm,workers=workers,value=v,low95=lo,high95=hi))
        v,lo,hi=interval(arm,6,arm,1)
        records.append(dict(metric='six_over_one',arm=arm,workers=6,value=v,low95=lo,high95=hi))
    study.write(study.path(a,'batch-summary.tsv'),records)

if __name__=='__main__':
    a=study.arguments(('freeze','measure','summary'))
    panel=[r for r in study.validate(a) if r['id'] in ('0','1')]
    assert len(panel)==32 and all(sum(int(r['bits'])==w for r in panel)==4 for w in study.WIDTHS)
    weights={int(r['bits']):min(float(r[k]) for k in ('sieve','mainline')) for r in study.table(a.first/'sieve_switch-fit.tsv')}
    payload=dict(source=study.bench.sha(Path(__file__)),resident_freeze=study.bench.sha(study.path(a,'freeze.json')),
                 expected_inputs=[r['n_hex'] for r in panel],rounds=ROUNDS,workers=(1,6),arms=study.ARMS,
                 weights=weights,selection='first two ids at each seed and width in the pinned confirmation panel',
                 scheduling='longest predicted first to least-loaded worker; rotate ties; total wall includes scheduling, process launch, input/output, and exit')
    freeze=study.path(a,'batch-freeze.json')
    if a.action=='freeze':
        with freeze.open('x') as f:json.dump(payload,f,indent=2);f.write('\n')
    else:
        assert json.loads(freeze.read_text())==json.loads(json.dumps(payload))
        if a.action=='measure':measures(a,panel,weights)
        else:summarize(a)
