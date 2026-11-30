"""Train one width switch on archived numbers, then validate it on disjoint certified semiprimes."""
import argparse
from collections import defaultdict
import csv
import ctypes
import gzip
import io
import json
import math
import os
import random
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'tifa104'))
import bench

ARMS=('stock','combined','mainline','embedded')
TRAIN=(112,120,128,140,160,180,200)
TEST=(112,128,144,152,160,168,176,180,184,192)
SEEDS=(550177,550189,550193)
FIELDS=('seed','id','bits','n_hex','p_hex','q_hex')
SERVICE=('n_hex','route','p_hex','q_hex','fallback','wall_ns')
def table(path):
    with path.open() as f:return list(csv.DictReader(f,delimiter='\t'))
def write(path,rows):
    out=io.StringIO();w=csv.DictWriter(out,rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
    if path.suffix=='.gz':path.write_bytes(gzip.compress(out.getvalue().encode(),mtime=0))
    else:path.write_text(out.getvalue())

class Cert:
    def __init__(self,lib):
        self.lib=ctypes.CDLL(str(lib))
        self.lib.pari_init.argtypes=[ctypes.c_size_t,ctypes.c_ulong]
        self.lib.strtoi.argtypes=[ctypes.c_char_p];self.lib.strtoi.restype=ctypes.c_void_p
        self.lib.isprime.argtypes=[ctypes.c_void_p];self.lib.isprime.restype=ctypes.c_long
        self.lib.pari_init(64_000_000,200_000)
    def prime(self,n):return self.lib.isprime(self.lib.strtoi(str(n).encode()))==1
    def close(self):self.lib.pari_close()

def freeze(a):
    a.out.mkdir()
    meta=dict(engines=ARMS,train=TRAIN,test=TEST,seeds=SEEDS,per_width=12,train_per_width=8,training_rounds=2,holdout_rounds=4,
              policy='single switch, midpoint between neighboring sampled training widths; minimize equal-width mean slowdown against best training arm; prefer constant on exact ties',
              interface='same GMP N only, exact FLINT primality and product verification, FLINT recovery inside clock, general TIFA, one thread, built-in SIQS settings, empty tuning dir',
              bins={f:bench.sha(a.build/f) for f in (['runner']+[x+'.dylib' for x in ARMS])},
              sources={p.name:bench.sha(p) for p in [HERE/x for x in ('hybrid_range.rs','hybrid_range_service.c','hybrid_range_adapter.c','hybrid_range_build.py','hybrid_range_study.py')]},
              stock_combined_archives=json.loads((a.build/'build.json').read_text())['input_archives'])
    (a.out/'hybrid_range-freeze.json').write_text(json.dumps(meta,indent=2)+'\n')

def training(a):
    archive=table(a.archive)
    joint=table(HERE.parent/'tifa104/joint_holdout-inputs.tsv')
    out=[]
    for w in TRAIN:
        if w in (112,128):
            rows=[r for r in joint if int(r['bits'])==w][:8]
        else:
            rows=[]
            for r in [r for r in archive if int(r['bits'])==w][:8]:
                p,q=sorted((int(r['p']),int(r['q'])));n=int(r['N'])
                rows.append(dict(zip(FIELDS,map(str,(0,r['idx'],w,f'{n:x}',f'{p:x}',f'{q:x}')))))
        assert len(rows)==8
        out.extend(rows)
    cert=Cert(a.pari)
    for r in out:
        p,q=(int(r[key],16) for key in ('p_hex','q_hex'));n=int(r['n_hex'],16)
        assert p<q and n==p*q and n.bit_length()==int(r['bits']) and cert.prime(p) and cert.prime(q)
    cert.close()
    write(a.out/'hybrid_range-training-inputs.tsv',out)

def newpanel(a):
    rngs=SEEDS
    cert=Cert(a.pari);out=[]
    for seed in rngs:
        for w in TEST:
            for i in range(4):
                rng=random.Random(f'hybrid-range:{seed}:{w}:{i}')
                def draw():
                    while True:
                        v=(1<<(w//2-1)) | rng.getrandbits(w//2-1) | 1
                        if cert.prime(v):return v
                while True:
                    p,q=sorted((draw(),draw()));n=p*q
                    if p<q and n.bit_length()==w:break
                out.append(dict(zip(FIELDS,map(str,(seed,i,w,f'{n:x}',f'{p:x}',f'{q:x}')))))
    cert.close()
    ints={r['n_hex'] for r in out}
    assert len(ints)==len(out)==120
    for path in list(HERE.parent.glob('**/*inputs*.tsv'))+[a.out/'hybrid_range-training-inputs.tsv']:
        if path.name=='hybrid_range-inputs.tsv':continue
        with path.open() as f:
            rows=csv.DictReader((l for l in f if not l.startswith('#')),delimiter='\t')
            if rows.fieldnames and 'n_hex' in rows.fieldnames:
                assert not any(r['n_hex'] in ints for r in rows),path
    assert all(int(r['N']) not in {int(n,16) for n in ints} for r in table(a.archive))
    write(a.out/'hybrid_range-inputs.tsv',out)

def get_routes(a):
    return [tuple(map(int,line.split())) for line in (a.out/'hybrid_range-route.cfg').read_text().splitlines()]
def routed(w,route):
    return ARMS[next(i for b,i in reversed(route) if w>=b)]
def run(a,engine,manifest,route,stamp=False):
    input_data=''.join(r['n_hex']+'\n' for r in manifest)
    cfg=a.out/'hybrid_range-route.cfg' if engine=='hybrid' else a.build/'direct.cfg'
    cmd=[a.build/'runner',a.build,engine,cfg]
    env=dict(os.environ,TIFA_TUNING_DIR=str(a.build/'empty'),OMP_NUM_THREADS='1')
    peak=0
    if stamp:
        with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as dst:
            src.write(input_data.encode());src.seek(0)
            proc=subprocess.Popen(cmd,stdin=src,stdout=dst,env=env)
            _,status,usage=os.wait4(proc.pid,0);proc.returncode=os.waitstatus_to_exitcode(status)
            assert proc.returncode==0
            dst.seek(0);output=dst.read().decode();peak=usage.ru_maxrss
    else:
        proc=subprocess.run(cmd,input=input_data,text=True,capture_output=True,check=True,env=env)
        output=proc.stdout;assert not proc.stderr,proc.stderr
    out=list(csv.DictReader(output.splitlines(),fieldnames=SERVICE,delimiter='\t'))
    for r,expected in zip(out,manifest,strict=True):
        for k in ('n_hex','p_hex','q_hex'):assert r[k]==expected[k]
        assert r['route']==(routed(int(expected['bits']),route) if engine=='hybrid' else engine)
        assert r['fallback'] in ('0','1') and int(r['wall_ns'])>0
    return out,peak

def measure(a,train):
    manifest=table(a.out/('hybrid_range-training-inputs.tsv' if train else 'hybrid_range-inputs.tsv'))
    arms=list(ARMS) if train else [*ARMS,'hybrid']
    route=[(0,0)] if train else get_routes(a)
    prefix='training' if train else 'holdout'
    raw=[]
    for rep in range(2 if train else 4):
        seq=manifest[:];random.Random(550211+rep//2).shuffle(seq)
        offset=(rep//2*2)%len(arms)
        order=arms[offset:]+arms[:offset]
        if rep%2:seq.reverse();order.reverse()
        for slot,engine in enumerate(order):
            path=a.out/f'{prefix}-{rep}-{engine}.part'
            if path.exists():out=table(path)
            else:
                out,_=run(a,engine,seq,route)
                write(path.with_suffix('.temp'),out);path.with_suffix('.temp').replace(path)
            for r,m in zip(out,seq,strict=True):
                assert r['n_hex']==m['n_hex'] and r['p_hex']==m['p_hex'] and r['q_hex']==m['q_hex']
                raw.append(dict(rep=rep,slot=slot,arm=engine,bits=m['bits'],**r))
            print(prefix,rep,engine,len(out),round(sum(int(r['wall_ns']) for r in out)/1e9,2),flush=True)
    write(a.out/(f'hybrid_range-{prefix}.tsv.gz'),raw)

def raw(a,train):
    tag='training' if train else 'holdout'
    with gzip.open(a.out/('hybrid_range-'+tag+'.tsv.gz'),'rt') as f:return list(csv.DictReader(f,delimiter='\t'))
def costs(obs):
    values=defaultdict(list)
    for r in obs:values[int(r['bits']),r['n_hex'],r['arm']].append(int(r['wall_ns']))
    return {k:statistics.median(v) for k,v in values.items()}

def choose(a):
    val=costs(raw(a,True))
    lookup={(w,k):statistics.mean(v for (ww,_,arm),v in val.items() if (ww,arm)==(w,k)) for w in TRAIN for k in ARMS}
    grid=[(lo+hi+1)//2 for lo,hi in zip(TRAIN,TRAIN[1:])]
    plans=[[(0,i)] for i in range(len(ARMS))]
    plans.extend([(0,i),(b,j)] for b in grid for i in range(len(ARMS)) for j in range(len(ARMS)) if i!=j)
    def score(r):
        return statistics.mean(lookup[w,routed(w,r)]/min(lookup[w,arm] for arm in ARMS) for w in TRAIN)
    plan=min(plans,key=lambda r:(score(r),len(r),r))
    (a.out/'hybrid_range-route.cfg').write_text(''.join(f'{b} {i}\n' for b,i in plan))
    write(a.out/'hybrid_range-training-widths.tsv',[dict(bits=w,selected=routed(w,plan),**{k:round(lookup[w,k]/1000,3) for k in ARMS}) for w in TRAIN])
    print('Selected',plan,score(plan))
def summary(a):
    val=costs(raw(a,False));manifest=table(a.out/'hybrid_range-inputs.tsv')
    route=get_routes(a);summary=[];ratios=[]
    for widths in [(w,) for w in TEST]+[TEST]:
        cases=[r for r in manifest if int(r['bits']) in widths]
        group=[[(w,r['n_hex']) for r in cases if int(r['bits'])==w] for w in widths]
        def mean(lookup,arm):return statistics.mean(val[w,n,arm] for w,n in lookup)/1000
        cells=sum(group,[]);meds={k:mean(cells,k) for k in (*ARMS,'hybrid')}
        tag=str(widths[0]) if len(widths)==1 else 'all'
        summary.append(dict(bits=tag,n=len(cells),route=routed(widths[0],route) if len(widths)==1 else 'mixed',**{k:round(v,3) for k,v in meds.items()}))
        for arm in ARMS:
            rng=random.Random(550217+sum(widths))
            boot=[]
            for _ in range(4000):
                sample=[rng.choice(g) for g in group for _ in g]
                x=sum(val[w,n,arm] for w,n in sample);y=sum(val[w,n,'hybrid'] for w,n in sample)
                boot.append(x/y)
            boot.sort()
            ratios.append(dict(bits=tag,reference=arm,speed=meds[arm]/meds['hybrid'],low95=boot[100],high95=boot[3899],wins=sum(val[w,n,arm]>val[w,n,'hybrid'] for w,n in cells)))
    write(a.out/'hybrid_range-widths.tsv',summary);write(a.out/'hybrid_range-ratios.tsv',ratios)
def memory(a):
    hand=table(a.out/'hybrid_range-inputs.tsv');route=get_routes(a);records=[]
    subset=[next(r for r in hand if int(r['bits'])==w) for w in TEST]
    for rep in range(3):
        for engine in [*ARMS,'hybrid']:
            out,peak=run(a,engine,subset,route,True)
            records.append(dict(rep=rep,engine=engine,peak_process_bytes=peak,inputs=len(out),fallbacks=sum(int(r['fallback']) for r in out)))
    write(a.out/'hybrid_range-rss.tsv',records)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['freeze','training','train','choose','new','measure','summary','rss'])
    for k in ('build','pari','archive','out'):p.add_argument(k,type=lambda x:Path(x).resolve())
    a=p.parse_args()
    if a.action=='freeze':freeze(a)
    else:
        frozen=json.loads((a.out/'hybrid_range-freeze.json').read_text())
        assert all(bench.sha(a.build/name)==h for name,h in frozen['bins'].items())
        assert all(bench.sha(HERE/name)==h for name,h in frozen['sources'].items())
        assert not list((a.build/'empty').iterdir())
        {'training':training,'train':lambda x:measure(x,True),'choose':choose,'new':newpanel,
         'measure':lambda x:measure(x,False),'summary':summary,'rss':memory}[a.action](a)
