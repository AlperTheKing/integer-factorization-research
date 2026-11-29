"""Validate both factors and all paired observations, then summarize complete times and work."""
import argparse
from collections import Counter
from pathlib import Path
from statistics import mean, median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cfrac104.bench_report import records, ratio_interval

METHODS=('stock','classical','disabled','root16','root64','shift64','all64','uniform')
REFINED=('classical','disabled','div16-4','rec16-4','rec8-8','rec16-8','rec32-8','rec64-8',
         'rec16-12','rec64-12','shift32-8')
COUNTERS=('polys','visits','promoted','candidates','full','pairs','promoted_pairs','native_lost')


def report(manifest, raw, refined):
    methods=REFINED if refined else METHODS
    seeds=(105277,105289) if refined else (105251,105263)
    inputs={}
    for r in records(manifest):
        n,p,q=(int(r[k],16) for k in ('n_hex','p_hex','q_hex'))
        key=tuple(int(r[k]) for k in ('seed','id','bits'))
        if n in inputs or p>=q or p*q!=n or n.bit_length()!=key[2]:
            raise ValueError('invalid manifest')
        inputs[n]=(key,p,q)
    keys={(s,i,72+i%33) for s in seeds for i in range(66)}
    if {row[0] for row in inputs.values()}!=keys or len(inputs)!=132: raise ValueError('invalid panel')
    rows={}
    for r in records(raw):
        n=int(r['n_hex'],16)
        m=r['method']
        key,p,q=inputs[n]
        if m not in methods or (n,m) in rows or key!=tuple(int(r[k]) for k in ('seed','id','bits')):
            raise ValueError('mismatched row')
        if (p,q)!=tuple(int(r[k],16) for k in ('prime1_hex','prime2_hex')): raise ValueError('incorrect factors')
        w,c=(list(map(int,r[k].split(','))) for k in ('wall_ns','cpu_ns'))
        counts=Counter({k:int(r[k]) for k in COUNTERS})
        if len(w)!=6 or len(c)!=6 or min(w+c)<=0 or min(counts.values())<0: raise ValueError('invalid observation')
        if counts['promoted_pairs']>min(counts['promoted'],counts['pairs']) or counts['promoted']>counts['visits']:
            raise ValueError('inconsistent audit')
        rows[n,m]=(median(w)/1000,median(c)/1000,int(r['fallback']),int(r['k']),counts)
    if len(rows)!=len(inputs)*len(methods): raise ValueError('incomplete observations')
    for n in inputs:
        if len({rows[n,m][3] for m in methods if m!='stock'})!=1 or rows[n,'disabled'][2]!=rows[n,'classical'][2]:
            raise ValueError('classical baseline mismatch')
        if refined and rows[n,'div16-4'][2:]!=rows[n,'rec16-4'][2:]: raise ValueError('root arithmetic mismatch')
    groups={'all':list(inputs)}
    for seed in seeds:
        groups[str(seed)]=[n for n,(key,p,q) in inputs.items() if key[0]==seed]
    for low,high in ((72,79),(80,87),(88,96),(97,104)):
        groups[f'{low}-{high}']=[n for n,(key,p,q) in inputs.items() if low<=key[2]<=high]
    print('group','method','n','wall_us','cpu_us','classical_ratio','lo95','hi95','disabled_ratio','fallbacks',*COUNTERS,sep='\t')
    for name,ns in groups.items():
        reference=[rows[n,'classical'][0] for n in ns]
        disabled=[rows[n,'disabled'][0] for n in ns]
        for m in methods:
            w=[rows[n,m][0] for n in ns]
            counts=sum((rows[n,m][4] for n in ns),Counter())
            low,high=ratio_interval(reference,w)
            numbers=[mean(w),mean(rows[n,m][1] for n in ns),mean(reference)/mean(w),low,high,mean(disabled)/mean(w)]
            print(name,m,len(ns),*(f'{x:.4f}' for x in numbers),sum(rows[n,m][2] for n in ns),*(counts[c] for c in COUNTERS),sep='\t')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('manifest',type=Path)
    ap.add_argument('raw',type=Path)
    ap.add_argument('--refined',action='store_true')
    args=ap.parse_args()
    report(args.manifest,args.raw,args.refined)
