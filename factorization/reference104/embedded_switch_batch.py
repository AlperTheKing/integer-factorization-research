"""Independent whole-batch comparison for the 156-bit TIFA/embedded msiqs route."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import tempfile
import time

from sieve_dispatch_batch import shards
from sieve_switch import WIDTHS, bench, table, write

# A Williams design over the two methods x two worker counts. Every block of four
# rounds has every configuration in every slot and each ordered neighbor once.
ARMS=('embedded','hybrid')
CONFIG=((1,'embedded'),(1,'hybrid'),(6,'embedded'),(6,'hybrid'))
ORDERS=((0,1,3,2),(1,2,0,3),(2,3,1,0),(3,0,2,1))
ROUNDS=8

def output(a,name): return a.out/('embedded_switch_batch-'+name)

def select(a):
    manifest=table(a.panel/'embedded_switch-inputs.tsv')
    ids=[r['n_hex'] for r in manifest]
    assert len(set(ids))==len(ids)==64
    panel=[]
    for w in WIDTHS:
        rows=[r for r in manifest if int(r['bits'])==w]
        assert len(rows)==8
        panel.extend(sorted(rows,key=lambda r:(int(r['id']),int(r['seed'])))[:4])
    return panel

def call(a,arm,rows):
    args=[a.build/'runner',a.build,arm,a.panel/'embedded_switch-route.cfg']
    env=dict(os.environ,TIFA_TUNING_DIR=str(a.build/'empty'),OMP_NUM_THREADS='1')
    with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as dst:
        src.write(''.join(r['n_hex']+'\n' for r in rows).encode());src.seek(0)
        child=subprocess.Popen(args,stdin=src,stdout=dst,stderr=subprocess.PIPE,env=env)
        _,status,usage=os.wait4(child.pid,0)
        child.returncode=os.waitstatus_to_exitcode(status)
        err=child.stderr.read();child.stderr.close()
        if child.returncode or err:raise RuntimeError((child.returncode,err))
        dst.seek(0)
        return dst.read().decode().splitlines(),usage.ru_maxrss

def measure(a,panel,weights):
    runs=[];factors=[];shard_stats=[]
    for rep in range(ROUNDS):
        for slot,cfg in enumerate(ORDERS[rep%4]):
            workers,arm=CONFIG[cfg]
            start=time.perf_counter_ns()
            batches,loads=shards(panel,workers,weights,rep)
            if workers==1:responses=[call(a,arm,batches[0])]
            else:
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    futures=[pool.submit(call,a,arm,g) for g in batches]
                    responses=[f.result() for f in futures]
            elapsed=time.perf_counter_ns()-start
            for j,(group,(lines,rss)) in enumerate(zip(batches,responses,strict=True)):
                total=0
                for expected,line in zip(group,lines,strict=True):
                    n,route,p,q,fb,ns=line.split()
                    assert (n,p,q)==(expected['n_hex'],expected['p_hex'],expected['q_hex'])
                    assert 1<int(p,16)<int(q,16) and int(n,16)==int(p,16)*int(q,16)
                    assert route==('sieve' if arm=='hybrid' and int(expected['bits'])<156 else 'embedded')
                    assert fb in ('0','1') and int(ns)>0
                    factors.append(dict(rep=rep,slot=slot,workers=workers,arm=arm,shard=j,bits=expected['bits'],n_hex=n,route=route,p_hex=p,q_hex=q,fallback=fb,wall_ns=ns))
                    total+=int(ns)
                shard_stats.append(dict(rep=rep,slot=slot,workers=workers,arm=arm,shard=j,inputs=len(group),predicted_us=round(loads[j],3),solver_ns=total,peak_child_rss_bytes=rss))
            runs.append(dict(rep=rep,slot=slot,workers=workers,arm=arm,inputs=len(panel),batch_ns=elapsed))
        print('completed round',rep+1,flush=True)
    write(output(a,'runs.tsv'),runs);write(output(a,'shards.tsv'),shard_stats)
    write(output(a,'factors.tsv.gz'),factors)

def summarize(a):
    obs=table(output(a,'runs.tsv'))
    raw={(int(r['rep']),r['arm'],int(r['workers'])):int(r['batch_ns']) for r in obs}
    assert len(raw)==ROUNDS*4
    def interval(x,y):
        def estimate(indices):
            den=statistics.median(raw[i,*y] for i in indices)
            num=32e9 if x is None else statistics.median(raw[i,*x] for i in indices)
            return num/den
        mid=estimate(range(ROUNDS))
        rng=random.Random(954413)
        v=sorted(estimate(rng.choices(range(ROUNDS),k=ROUNDS)) for _ in range(4000))
        return mid,v[100],v[3899]
    out=[]
    for arm in ARMS:
        for w in (1,6):
            v,lo,hi=interval(None,(arm,w))
            out.append(dict(metric='inputs_s',arm=arm,workers=w,value=v,low95=lo,high95=hi))
        v,lo,hi=interval((arm,1),(arm,6))
        out.append(dict(metric='six_over_one',arm=arm,workers=6,value=v,low95=lo,high95=hi))
    for w in (1,6):
        v,lo,hi=interval(('embedded',w),('hybrid',w))
        out.append(dict(metric='hybrid_over_embedded',arm='hybrid',workers=w,value=v,low95=lo,high95=hi))
    write(output(a,'summary.tsv'),out)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('freeze','measure','summary'))
    for arg in ('build','panel','fit','out'):p.add_argument(arg,type=lambda v:Path(v).resolve())
    a=p.parse_args()
    cfg=a.panel/'embedded_switch-route.cfg'
    assert cfg.read_text()=='0 1\n156 3\n'
    assert not list((a.build/'empty').iterdir())
    panel=select(a)
    weights={int(r['bits']):min(float(r[k]) for k in ('sieve','mainline')) for r in table(a.fit)}
    assert set(weights)==set(WIDTHS)
    meta=dict(arms=ARMS,rounds=ROUNDS,design=ORDERS,config=CONFIG,seed='sieve_dispatch_batch.shards, 815419+round',workers=(1,6),
              selected='four per width, lowest (id, seed) in fresh 64-input panel',ids=[r['n_hex'] for r in panel],
              source=bench.sha(Path(__file__)),shards_source=bench.sha(Path(__file__).with_name('sieve_dispatch_batch.py')),
              route=bench.sha(cfg),manifest=bench.sha(a.panel/'embedded_switch-inputs.tsv'),fit=bench.sha(a.fit),
              libraries={k:bench.sha(a.build/(k+'.dylib')) for k in ('sieve','embedded')},runner=bench.sha(a.build/'runner'),
              timing='parent wall includes common input-only job scheduling, temporary shard input and output, fresh process start, solving, sorting, output collection and exit; parent label validation afterward')
    if a.action=='freeze':
        a.out.mkdir()
        with output(a,'freeze.json').open('x') as f:json.dump(meta,f,indent=2);f.write('\n')
        return
    assert json.loads(output(a,'freeze.json').read_text())==json.loads(json.dumps(meta))
    if a.action=='measure':measure(a,panel,weights)
    else:summarize(a)

if __name__=='__main__':main()
