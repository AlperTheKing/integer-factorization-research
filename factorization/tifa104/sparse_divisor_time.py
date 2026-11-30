"""Paired complete TIFA versus sparse filters with and without number-specific root setup."""
import argparse
from collections import defaultdict
import csv
import json
import os
import random
import statistics
import subprocess
from pathlib import Path
import bench
import ext_study
import sparse_divisor_study as study
from sparse_divisor_frontier import digest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['freeze','measure','verify'])
    for name in ('binary','original','base','grid','out'):p.add_argument(name,type=Path)
    a=p.parse_args()
    observations=study.audit.records(a.out/'sparse_divisor-frontier.tsv')
    groups=list(dict.fromkeys(r['policy'] for r in observations))
    policy={r['policy']:(r['y'],r['t']) for r in observations}
    rows={(r['policy'],r['n_hex']):r for r in observations}
    manifests=study.audit.records(study.HERE/'square_tail-stage-inputs.tsv')
    arms=['combined']+[g+' '+m for g in groups for m in ('full','prepared')]
    anchor=a.out/'sparse_divisor-time-freeze.json'
    cfg=dict(arms=arms,rounds=14,shuffle_seed=550123,interval='4000 paired N resamples',study=digest(Path(__file__)),rust=digest(study.HERE/'sparse_divisor_norm.rs'),
             binary=digest(a.binary),base=digest(a.base),grid=digest(a.grid),scope='native polynomials and stop supplied; mark union only; no classification or fallback on missed cases')
    if a.action=='freeze':
        with anchor.open('x') as f:json.dump(cfg,f,indent=2);f.write('\n')
        return
    assert json.loads(anchor.read_text())==cfg
    plans={(g,r['n_hex']):(a.out/(g+'-'+r['n_hex']+'.frames')).read_text() for r in manifests for g in groups}
    env=dict(os.environ,TIFA_TUNING_DIR=str(a.grid.resolve().parent),OMP_NUM_THREADS='1')
    if a.action=='verify':
        for g in groups:
            data=''.join(plans[g,r['n_hex']] for r in manifests).encode()
            own=subprocess.check_output([a.binary,'emit',*policy[g]],input=data)
            ref=subprocess.check_output([a.original,'sparse',*policy[g]],input=data)
            assert own==ref
            print(g,len(own),'bits matched')
        return
    values=defaultdict(list);raw=[]
    for rep in range(14):
        nums=manifests[:]
        random.Random(550123+rep//2).shuffle(nums)
        order=arms[rep//2:]+arms[:rep//2]
        if rep%2:nums.reverse();order.reverse()
        for slot,arm in enumerate(order):
            if arm=='combined':
                proc=subprocess.run([a.base],input=ext_study.payload(nums),text=True,capture_output=True,check=True,env=env)
                output=[]
                for r,ref in zip(csv.DictReader(proc.stdout.splitlines(),delimiter='\t'),nums,strict=True):
                    assert all(r[k]==ref[k] for k in bench.FIELDS) and r['fallback']=='0'
                    output.append((r['n_hex'],int(r['wall_ns'])))
            else:
                g,mode=arm.split()
                proc=subprocess.run([a.binary,mode,*policy[g]],input=''.join(plans[g,r['n_hex']] for r in nums),text=True,capture_output=True,check=True)
                output=[]
                for line,ref in zip(proc.stdout.splitlines(),nums,strict=True):
                    hn,ns,count,check=line.split()
                    assert hn==ref['n_hex'] and (count,check)==(rows[g,hn]['paid_candidates'],rows[g,hn]['sum_offsets'])
                    output.append((hn,int(ns)))
            for hn,ns in output:
                values[hn,arm].append(ns)
                raw.append(dict(round=rep,slot=slot,arm=arm,n_hex=hn,wall_ns=ns))
    study.put(a.out/'sparse_divisor-times.tsv',raw)
    summary=[]
    for arm in arms[1:]:
        costs=[(statistics.median(values[r['n_hex'],'combined']),statistics.median(values[r['n_hex'],arm])) for r in manifests]
        xx,yy=map(statistics.mean,zip(*costs))
        rng=random.Random(550123);boot=[]
        for _ in range(4000):
            x,y=map(sum,zip(*(rng.choice(costs) for _ in costs)));boot.append(x/y)
        boot.sort()
        summary.append(dict(arm=arm,complete_us=xx/1000,mark_us=yy/1000,complete_over_mark=xx/yy,low95=boot[100],high95=boot[3899]))
    study.put(a.out/'sparse_divisor-time-summary.tsv',summary)

if __name__=='__main__':main()
