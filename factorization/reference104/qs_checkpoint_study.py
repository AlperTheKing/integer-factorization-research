"""Paired SIQS-checkpoint factorization on certified mixed semiprimes."""
import argparse
from collections import defaultdict
import csv
import json
import math
import os
from pathlib import Path
import random
import statistics as st
import subprocess
from hybrid_shape_study import draw_candidate_prime, read, write, GRID_SHA
from hybrid_shape_build import digest
from sieve_switch import Cert
HERE=Path(__file__).resolve().parent
WIDTHS=(96,112,128)
SHAPES=('p20','p26','p32','balanced')
SEEDS=(1793301,1793327,1793351,1793387)
FIELD='mode n_hex p_hex q_hex wall_ns seen positions gained pairs stored target candidates tried hit b1 curves block_ns remaining_ns'.split()

def fresh(pari):
    rows=[]; cert=Cert(pari)
    for seed in SEEDS:
        for bits in WIDTHS:
            for shape in SHAPES:
                small=bits//2 if shape=='balanced' else int(shape[1:])
                for idx in range(8):
                    rng=random.Random(f'qs-checkpoint:{seed}:{bits}:{shape}:{idx}')
                    while True:
                        p,q=sorted((draw_candidate_prime(small,rng),draw_candidate_prime(bits-small,rng)))
                        n=p*q
                        if p!=q and n.bit_length()==bits: break
                    assert cert.prime(p) and cert.prime(q)
                    rows.append(dict(seed=seed,bits=bits,shape=shape,idx=idx,n_hex=f'{n:x}',p_hex=f'{p:x}',q_hex=f'{q:x}'))
    cert.close()
    ns={r['n_hex'] for r in rows}
    assert len(ns)==len(rows)==384
    for f in HERE.parent.glob('**/*inputs*.tsv'):
        if f.name=='qs_checkpoint-inputs.tsv':continue
        with f.open() as h:
            for r in csv.DictReader((x for x in h if not x.startswith('#')),delimiter='\t'):
                assert r.get('n_hex','').lower().removeprefix('0x') not in ns,f
    return rows

def record(a,phase,rows,modes,policy,path):
    result=[]
    for bits in WIDTHS:
        pop=[r for r in rows if int(r['bits'])==bits]
        r0=next(r for r in read(HERE/'hybrid_shape-inputs.tsv') if r['panel']=='warm' and int(r['bits'])==bits)
        seq=[(-1,i,m,r0) for i,m in enumerate(modes)]
        for rep in range(len(modes)*2):
            ordered=random.Random(867161+bits+rep).sample(pop,len(pop))
            for j,r in enumerate(ordered):
                order=modes[(j+rep)%len(modes):]+modes[:(j+rep)%len(modes)]
                if rep>=len(modes):order=order[::-1]
                seq.extend((rep,slot,m,r) for slot,m in enumerate(order))
        def arg(mode):
            return policy[str(bits)][0 if mode=='G' else 1] if mode in 'GR' else 0
        msg=''.join(f"{mode} {arg(mode):.17g} {r['n_hex']}\n" for rep,slot,mode,r in seq)
        env=dict(os.environ,OMP_NUM_THREADS='1',TIFA_TUNING_DIR=str(a.grid.parent if bits==96 else a.build/'empty'))
        proc=subprocess.run([a.build/'runner',a.ref],env=env,input=msg,text=True,capture_output=True)
        if proc.returncode:raise RuntimeError((proc.returncode,proc.stderr,proc.stdout[-1800:]))
        assert not proc.stderr
        for (rep,slot,m,r),line in zip(seq,proc.stdout.splitlines(),strict=True):
            result_row=dict(zip(FIELD,line.split(),strict=True))
            assert [result_row[k] for k in ('mode','n_hex','p_hex','q_hex')]==[m,r['n_hex'],r['p_hex'],r['q_hex']]
            assert int(result_row['positions'])>=int(result_row['gained'])>=int(result_row['pairs'])
            if rep>=0:
                result.append(dict(phase=phase,seed=r['seed'],bits=bits,shape=r['shape'],idx=r['idx'],rep=rep,slot=slot,**result_row))
    write(path,result[0].keys(),result)

def medians(rows):
    grouped=defaultdict(list)
    for r in rows:grouped[r['n_hex'],r['mode']].append(r)
    info={}
    for (n,m),rs in grouped.items():
        for k in ('seen','positions','gained','pairs','stored','target','candidates','tried','hit','b1','curves'):
            assert len({r[k] for r in rs})==1,(n,m,k)
        info[n,m]=dict(rs[0])
        for k in ('wall_ns','block_ns','remaining_ns'):
            info[n,m][k]=st.median(int(r[k]) for r in rs)
    return info

def choose(raw):
    d=medians(raw)
    pool=defaultdict(list)
    for (n,m),r in d.items():
        if m=='N' and r['seen']=='1':
            rate=1e6*int(r['gained'])/int(r['positions'])
            pool[r['bits']].append((rate,r['wall_ns']-d[n,'A']['wall_ns']))
    choices={}
    for part in (.25,.5,.75):
        rules={};savings=0
        for w,group in pool.items():
            vals=sorted(x for x,_ in group)
            thresh=vals[math.ceil(part*len(vals))-1]
            active=[gain for v,gain in group if v<=thresh]
            rules[w]=[thresh,len(active)/len(group)]
            savings+=sum(active)
        choices[part]=(savings,rules)
    best=max(choices,key=lambda p:choices[p][0])
    return dict(quantile=best,threshold_rate=choices[best][1],training_eligible={w:len(v) for w,v in pool.items()},
                net_saved_ns={p:v[0] for p,v in choices.items()})

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('phase',choices=('freeze','train','fit','holdout'))
    for k in ('build','ref','grid','pari','out'):
        ap.add_argument(k,type=lambda x:Path(x).resolve())
    a=ap.parse_args()
    dest=lambda s:a.out/('qs_checkpoint-'+s)
    if a.phase=='freeze':
        a.out.mkdir()
        (a.build/'empty').mkdir(exist_ok=True)
        assert not list((a.build/'empty').iterdir())
        rows=fresh(a.pari);write(dest('inputs.tsv'),rows[0].keys(),rows)
    pin=dict(seeds=SEEDS,inputs=digest(dest('inputs.tsv')),training=digest(HERE/'shape_budget-inputs.tsv'),grid=digest(a.grid),
             runner=digest(a.build/'runner'),control=digest(a.ref),study=digest(Path(__file__)),
             build=json.loads((a.build/'build.json').read_text()),widths=WIDTHS,shapes=SHAPES,
             fit='best of first-progress rate quantiles 0.25, 0.50, 0.75 pooled on development; separate threshold per width, width-specific matched rate',
             primary='paired full-service production reference over progress-gated service on holdout; compare also instrumented never, always and progress-independent hash gate',
             positions='sum scanned coordinate counts up to completion of first native acceptance batch, including partial chunks',
             extra='unchanged next whole ECM level after stock failure; resume same SIQS state on miss')
    assert pin['grid']==GRID_SHA
    if a.phase=='freeze':
        dest('freeze.json').write_text(json.dumps(pin,indent=2)+'\n')
        return
    assert json.loads(dest('freeze.json').read_text())==json.loads(json.dumps(pin))
    if a.phase=='train':
        rows=[r for r in read(HERE/'shape_budget-inputs.tsv') if r['panel'] in ('confirm_a','confirm_b')]
        assert len(rows)==192
        record(a,'train',rows,'NA',{},dest('train.tsv.gz'))
    elif a.phase=='fit':
        fit=choose(read(dest('train.tsv.gz')))
        dest('policy.json').write_text(json.dumps(fit,indent=2)+'\n')
    else:
        policy=json.loads(dest('policy.json').read_text())
        record(a,'holdout',read(dest('inputs.tsv')),'SNAGR',policy['threshold_rate'],dest('holdout.tsv.gz'))
if __name__=='__main__':main()
