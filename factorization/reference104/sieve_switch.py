"""Compare a width-based choice of SIQS-first TIFA or mainline msiqs with the general policy."""
import argparse
from collections import defaultdict
import csv
import gzip
import json
import os
from pathlib import Path
import random
import shutil
import statistics as stats
import subprocess

import hybrid_range_study as wide
from hybrid_range_study import HERE, bench, table, write, Cert

ARMS=('general','sieve','mainline')
WIDTHS=(128,144,152,160,168,176,184,192)
SEEDS=(750827,750833)
def path(a, name): return a.out/('sieve_switch-'+name)

def build(a):
    a.build.mkdir()
    (a.build/'empty').mkdir()
    (a.build/'direct.cfg').write_text('0 0\n')
    recorded=json.loads((a.wide/'build.json').read_text())
    cmd=next(list(c) for c in recorded['commands'] if c[-1].endswith('/combined.dylib'))
    source = HERE/'hybrid_range_adapter.c'
    assert source.read_text().count('TIFA_FACTOR_RANDOM') == 1
    changed = a.build/'sieve.c'
    changed.write_text(source.read_text().replace('TIFA_FACTOR_RANDOM','TIFA_FACTOR_BALANCED'))
    index=next(i for i,s in enumerate(cmd) if s.endswith('/hybrid_range_adapter.c'))
    assert bench.sha(Path(cmd[index+1]))==recorded['input_archives'][1]
    cmd[index]=str(changed)
    cmd[-1]=str(a.build/'sieve.dylib')
    subprocess.run(cmd,check=True)
    for src,dest in [('combined','general'),('mainline','mainline')]:
        shutil.copyfile(a.wide/(src+'.dylib'),a.build/(dest+'.dylib'))
    service=(HERE/'hybrid_range_service.c').read_text()
    old='"stock","combined","mainline","embedded"'
    assert service.count(old)==1
    cfile=a.build/'service.c'
    cfile.write_text(service.replace(old,'"general","sieve","mainline","unused"'))
    args=next(list(c) for c in recorded['commands'] if c[-1].endswith('/runner'))
    i=next(i for i,s in enumerate(args) if s.endswith('/hybrid_range_service.c'))
    args[i]=str(cfile);args[-1]=str(a.build/'runner')
    subprocess.run(args,check=True)

def freeze(a):
    a.out.mkdir()
    pins={p.name:bench.sha(p) for p in [a.build/'runner',*[a.build/(m+'.dylib') for m in ARMS]]}
    with path(a,'freeze.json').open('x') as f:
        json.dump(dict(binaries=pins,study=bench.sha(Path(__file__)),training=bench.sha(a.training),
                       widths=WIDTHS,seeds=SEEDS,holdout_reps=4,
                       policy='one switch between unconditional no-prepass TIFA and mainline msiqs, minimize mean relative time across training widths, using only N bit length on calls'),f,indent=2)
    source=table(a.training)
    out=[r for w in WIDTHS for r in [r for r in source if int(r['bits'])==w][:6]]
    assert len(out)==len(WIDTHS)*6
    write(path(a,'training-inputs.tsv'),out)

def run(a,arm,items):
    env=dict(os.environ,OMP_NUM_THREADS='1',TIFA_TUNING_DIR=str(a.build/'empty'))
    cfg=path(a,'route.cfg') if arm=='hybrid' else a.build/'direct.cfg'
    raw=subprocess.run([a.build/'runner',a.build,arm,cfg],text=True,input=''.join(r['n_hex']+'\n' for r in items),
                       env=env,capture_output=True,check=True,timeout=180)
    lines=[]
    for line,r in zip(raw.stdout.splitlines(),items,strict=True):
        hn,choice,p,q,fb,ns=line.split()
        assert (hn,p,q)==(r['n_hex'],r['p_hex'],r['q_hex']) and int(ns)>0
        if arm!='hybrid':assert choice==arm
        lines.append(dict(n_hex=hn,bits=r['bits'],route=choice,fallback=int(fb),wall_ns=int(ns)))
    return lines

def measure(a,training):
    items=table(path(a,'training-inputs.tsv' if training else 'inputs.tsv'))
    arms=('sieve','mainline') if training else (*ARMS,'hybrid')
    obs=[]
    for i in range(2 if training else 4):
        order=arms[i:]+arms[:i]
        cells=items[:]
        random.Random(10607+i).shuffle(cells)
        for slot,arm in enumerate(order):
            lines=run(a,arm,cells)
            for r in lines:obs.append(dict(rep=i,slot=slot,arm=arm,**r))
    write(path(a,('training' if training else 'holdout')+'.tsv.gz'),obs)

def getmed(a, phase):
    obs=defaultdict(list)
    with gzip.open(path(a,phase+'.tsv.gz'),'rt') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            key=int(r['bits']),r['n_hex'],r['arm']
            assert int(r['fallback'])==0
            obs[key].append(int(r['wall_ns'])/1000)
    assert all(len(v)==(2 if phase=='training' else 4) for v in obs.values())
    return {k:stats.median(v) for k,v in obs.items()}

def choose(a):
    m=getmed(a,'training')
    grid=[0]+[(x+y+1)//2 for x,y in zip(WIDTHS,WIDTHS[1:])]+[256]
    scores={w:{e:stats.mean(t for (b,n,k),t in m.items() if b==w and k==e) for e in ('sieve','mainline')} for w in WIDTHS}
    def regret(t):
        return stats.mean(v['sieve' if w<t else 'mainline']/min(v.values()) for w,v in scores.items())
    cut=min(grid,key=regret)
    cfg='0 2\n' if cut==0 else ('0 1\n' if cut==256 else f'0 1\n{cut} 2\n')
    path(a,'route.cfg').write_text(cfg)
    write(path(a,'fit.tsv'),[dict(bits=w,sieve=v['sieve'],mainline=v['mainline'],cut=cut) for w,v in scores.items()])
    print('Frozen width switch',cut)

def new(a):
    assert path(a,'route.cfg').exists()
    crt=Cert(a.pari); rows=[]
    for w in WIDTHS:
        for seed in SEEDS:
            rng=random.Random(f'sieve-switch:{w}:{seed}')
            def prime():
                while True:
                    x=(1<<(w//2-1))|rng.getrandbits(w//2-1)|1
                    if crt.prime(x):return x
            for idx in range(4):
                while True:
                    p,q=sorted((prime(),prime()));n=p*q
                    if p<q and n.bit_length()==w:break
                rows.append(dict(seed=seed,id=idx,bits=w,n_hex=f'{n:x}',p_hex=f'{p:x}',q_hex=f'{q:x}'))
    crt.close()
    nums={r['n_hex'] for r in rows};assert len(nums)==len(rows)==64
    for f in [a.training,*HERE.parent.glob('**/*inputs*.tsv')]:
        if f.name=='sieve_switch-inputs.tsv':continue
        with f.open() as h:
            old=csv.DictReader((s for s in h if not s.startswith('#')),delimiter='\t')
            if old.fieldnames and 'n_hex' in old.fieldnames:
                assert all(r['n_hex'].lower().removeprefix('0x') not in nums for r in old),f
    write(path(a,'inputs.tsv'),rows)

def summary(a):
    m=getmed(a,'holdout')
    result=[]
    for tag,ws in [(str(b),[b]) for b in WIDTHS]+[('all',list(WIDTHS))]:
        groups=[[n for w,n,e in m if w==b and e=='hybrid'] for b in ws]
        assert all(len(g)==8 for g in groups)
        for e in (*ARMS,'hybrid'):
            pairs=[[(m[w,n,e],m[w,n,'hybrid']) for n in group] for w,group in zip(ws,groups,strict=True)]
            items=sum(pairs,[])
            rng=random.Random(712317)
            ratios=[]
            for _ in range(4000):
                samp=[r for g in pairs for r in rng.choices(g,k=len(g))]
                x,y=map(sum,zip(*samp));ratios.append(x/y)
            ratios.sort()
            x,y=map(stats.mean,zip(*items))
            result.append(dict(bits=tag,n=len(items),engine=e,mean_us=round(x,3),engine_over_hybrid=round(x/y,6),lo95=round(ratios[100],6),hi95=round(ratios[3899],6)))
    write(path(a,'summary.tsv'),result)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=['build','freeze','train','choose','new','measure','summary'])
    for arg in ('wide','build','training','pari','out'):
        ap.add_argument(arg,type=lambda v:Path(v).resolve())
    a=ap.parse_args()
    if a.action not in ('build','freeze'):
        pin=json.loads(path(a,'freeze.json').read_text())
        assert all(bench.sha(a.build/k)==v for k,v in pin['binaries'].items()) and pin['study']==bench.sha(Path(__file__))
    {'build':build,'freeze':freeze,'train':lambda a:measure(a,True),'choose':choose,'new':new,
     'measure':lambda a:measure(a,False),'summary':summary}[a.action](a)
