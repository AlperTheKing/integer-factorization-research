"""Time complete N-only factorization while controlling both width and factor shape."""
import argparse
from collections import defaultdict
import csv
import ctypes
import gzip
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys

from hybrid_shape_build import HERE, ARMS, digest
sys.path.insert(0,str(HERE.parent/'lp104'))
from inputs import draw_candidate_prime
sys.path.insert(0,str(HERE.parent/'tifa104'))
from joint_holdout import GRID_SHA

WIDTHS=(96,112,128)
SEEDS={'train':669701,'holdout':669713,'warm':669743}
SHAPES=('p20','p26','p32','balanced')
INPUT_FIELDS='panel seed bits shape idx n_hex p_hex q_hex'.split()
TIME_FIELDS='panel round slot bits shape idx n_hex method chosen fallback wall_ns curve_hit'.split()


def write(path, fields, rows):
    op=gzip.open if path.suffix=='.gz' else open
    with op(path,'wt') as f:
        w=csv.DictWriter(f,fieldnames=fields,delimiter='\t',lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def read(path):
    op=gzip.open if path.suffix=='.gz' else open
    with op(path,'rt') as f:
        return list(csv.DictReader(f,delimiter='\t'))


def generate(lib):
    labels=ctypes.CDLL(str(lib))
    labels.pari_init.argtypes=[ctypes.c_size_t,ctypes.c_ulong]
    labels.strtoi.argtypes=[ctypes.c_char_p]
    labels.strtoi.restype=ctypes.c_void_p
    labels.isprime.argtypes=[ctypes.c_void_p]
    labels.isprime.restype=ctypes.c_long
    labels.pari_init(16<<20,500000)
    rows=[]
    seen=set()
    try:
        for panel,seed in SEEDS.items():
            for bits in WIDTHS:
                for shape in (('balanced',) if panel=='warm' else SHAPES):
                    small=bits//2 if shape=='balanced' else int(shape[1:])
                    for idx in range(1 if panel=='warm' else 8):
                        rng=random.Random(f'shape-pair:{seed}:{bits}:{shape}:{idx}')
                        while True:
                            p,q=sorted([draw_candidate_prime(small,rng),draw_candidate_prime(bits-small,rng)])
                            n=p*q
                            if n.bit_length()==bits and p!=q and n not in seen:
                                break
                        assert all(labels.isprime(labels.strtoi(str(x).encode())) for x in (p,q))
                        seen.add(n)
                        rows.append(dict(zip(INPUT_FIELDS,(panel,seed,bits,shape,idx,f'{n:x}',f'{p:x}',f'{q:x}'))))
    finally:
        labels.pari_close()
    old=HERE/'hybrid_shape-inputs.tsv'
    for path in HERE.parent.glob('**/*inputs*.tsv'):
        if path==old:
            continue
        with path.open() as f:
            for r in csv.DictReader((x for x in f if not x.startswith('#')),delimiter='\t'):
                if r.get('n_hex'):
                    assert int(r['n_hex'],16) not in seen,path
    return rows


def measure(panel, records, a, dest):
    names=list(ARMS)+( ['hybrid'] if panel=='holdout' else [])
    observations=[]
    for rep in range(len(names)):
        order=names[rep:]+names[:rep]
        for bits in WIDTHS:
            batch=[r for r in records if r['panel']==panel and int(r['bits'])==bits]
            assert len(batch)==32
            random.Random(77213+rep*199+bits).shuffle(batch)
            warm,=[r for r in records if r['panel']=='warm' and int(r['bits'])==bits]
            items=[warm,*batch]
            data=''.join(r['n_hex']+'\n' for r in items)
            env=dict(os.environ,TIFA_TUNING_DIR=str(a.grid.parent if bits==96 else a.build/'empty'),
                     OMP_NUM_THREADS='1',RAYON_NUM_THREADS='1')
            for slot,name in enumerate(order):
                config=dest('policy.cfg') if name=='hybrid' else a.build/'direct.cfg'
                raw=subprocess.run([a.build/'runner',a.build,name,config],input=data,env=env,
                                   capture_output=True,text=True,check=True,timeout=60).stdout
                for i,(out,target) in enumerate(zip(raw.splitlines(),items,strict=True)):
                    hn,method,p,q,fb,ns,hit=out.split('\t')
                    assert (hn,p,q)==(target['n_hex'],target['p_hex'],target['q_hex'])
                    assert int(fb) in (0,1) and int(hit) in (0,1) and int(ns)>0
                    if name!='hybrid':assert method==name
                    if hit=='1':assert method=='curve' and fb=='0'
                    if i:
                        observations.append(dict(zip(TIME_FIELDS,(panel,rep,slot,bits,target['shape'],
                            target['idx'],hn,name,method,fb,ns,hit))))
    assert len(observations)==96*len(names)**2
    write(dest(panel+'-cases.tsv.gz'),TIME_FIELDS,observations)


def medians(rows):
    groups=defaultdict(list)
    for r in rows:
        groups[int(r['bits']),r['shape'],r['method'],r['n_hex']].append(int(r['wall_ns']))
    return {k:statistics.median(x)/1000 for k,x in groups.items()}


def fit(dest):
    v=medians(read(dest('train-cases.tsv.gz')))
    picks={}
    scores=[]
    for bits in WIDTHS:
        m={}
        for mode in ARMS:
            times=[val for (w,s,arm,n),val in v.items() if w==bits and arm==mode]
            assert len(times)==32
            m[mode]=statistics.mean(times)
            scores.append({'bits':bits,'method':mode,'training_us':f'{m[mode]:.3f}'})
        picks[bits]=min(m,key=m.get)
    cfg=''.join(f'{0 if i==0 else w} {ARMS.index(picks[w])}\n' for i,w in enumerate(WIDTHS))
    dest('policy.cfg').write_text(cfg)
    write(dest('training.tsv'),('bits','method','training_us'),scores)


def summary(dest):
    rows=read(dest('holdout-cases.tsv.gz'))
    names=(*ARMS,'hybrid')
    v=medians(rows)
    summary=[]
    for w in WIDTHS:
        for shape in (*SHAPES,'mix'):
            times={arm:{n:t for (b,s,m,n),t in v.items() if b==w and (shape=='mix' or s==shape) and m==arm}
                   for arm in names}
            avg={m:statistics.mean(d.values()) for m,d in times.items()}
            assert all(len(d)==(32 if shape=='mix' else 8) for d in times.values())
            fastest=min(ARMS,key=avg.get)
            for arm in names:
                x=times[arm]; baseline=times['combined']
                inputs=sorted(x)
                sub=[r for r in rows if int(r['bits'])==w and r['method']==arm and (r['shape']==shape or shape=='mix')]
                assert len(sub)==len(x)*len(names)
                wins=sum(all(x[n]<=times[other][n] for other in ARMS) for n in x)
                # The mix estimate preserves all four factor-size bands in the resamples.
                categories={r['n_hex']:r['shape'] for r in sub}
                bands=[[n for n in inputs if categories[n]==s] for s in SHAPES]
                rng=random.Random(873113+w)
                ratios=[]
                for _ in range(2000):
                    draw=[rng.choice(band) for band in bands for _ in band]
                    ratios.append(sum(baseline[n] for n in draw)/sum(x[n] for n in draw))
                ratios.sort()
                summary.append(dict(bits=w,shape=shape,method=arm,inputs=len(x),mean_us=f'{avg[arm]:.3f}',
                                    baseline_div_method=f'{avg["combined"]/avg[arm]:.5f}',
                                    lo95=f'{ratios[49]:.5f}',hi95=f'{ratios[1949]:.5f}',
                                    wins_against_fixed= wins,fastest_fixed=fastest,
                                    curve_hits=len({r['n_hex'] for r in sub if r['curve_hit']=='1'}),
                                    fallback_calls=sum(int(r['fallback']) for r in sub)))
    write(dest('summary.tsv'),summary[0].keys(),summary)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('freeze','train','fit','holdout','summary'))
    for name in ('build','grid','libpari','out'):
        p.add_argument(name,type=lambda s:Path(s).resolve())
    a=p.parse_args()
    dest=lambda suffix:a.out/('hybrid_shape-'+suffix)
    hashes=json.loads((a.build/'build.json').read_text())
    assert hashes['binaries']=={**{k:digest(a.build/(k+'.dylib')) for k in ARMS},'runner':digest(a.build/'runner')}
    assert digest(a.grid)==GRID_SHA
    frozen=dict(seeds=SEEDS,widths=WIDTHS,shapes=SHAPES,engines=ARMS,build=hashes,grid=GRID_SHA,
                source=digest(Path(__file__)),design='8 products per cell per panel, two disjoint panels; true shape hidden; seven Latin rotations train, eight holdout; fixed select minimum mean by only total width with four shapes weighted equally',
                clocks='full mpz pair, FLINT proven prime checks and product; incomplete work charged to FLINT fallback; each invocation warms a separate certified product')
    if a.action=='freeze':
        a.out.mkdir()
        with dest('freeze.json').open('x') as f: json.dump(frozen,f,indent=2);f.write('\n')
        write(dest('inputs.tsv'),INPUT_FIELDS,generate(a.libpari))
        return
    assert json.loads(dest('freeze.json').read_text())==json.loads(json.dumps(frozen))
    if a.action in ('train','holdout'):measure(a.action,read(dest('inputs.tsv')),a,dest)
    elif a.action=='fit':fit(dest)
    else:summary(dest)


if __name__=='__main__':
    main()
