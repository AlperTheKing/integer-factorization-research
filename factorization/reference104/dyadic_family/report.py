"""Freeze width-only choices on training and summarize paired complete calls."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import random
from statistics import mean, median
from measure import read, save

def medians(rows):
    groups=defaultdict(list)
    shape={}
    hits={}
    for r in rows:
        arm,n=r['arm'],r['n_hex']
        groups[arm,n].append(int(r['wall_ns'])/1000)
        shape[n]=(int(r['bits']),r['shape'])
        hits[arm,n]=int(r['hit'])
    return {key:median(v) for key,v in groups.items()},shape,hits

def freeze(folder,target):
    policy={}
    for threads in (1,2):
        path=folder/f'native{threads}-train-calls.tsv.gz'
        v,shapes,_=medians(read(path))
        choice={}
        for bits in sorted({b for b,_ in shapes.values()}):
            ids=[n for n,(width,_) in shapes.items() if width==bits]
            costs={e:sum(v[f'e{e}-{threads}',n] for n in ids) for e in (0,2,3,4)}
            best=min(costs,key=costs.get)
            choice[str(bits)]=best if costs[0]>=1.05*costs[best] else 0
        policy[str(threads)]={'choice':choice,'training_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    data=json.dumps(policy,indent=2,sort_keys=True)+'\n'
    if target.exists() and target.read_text()!=data:
        raise ValueError('refusing to replace an already frozen policy')
    target.write_text(data)

def paired(ids,shape,values,baseline,arm):
    strata=defaultdict(list)
    for n in ids:
        strata[shape[n]].append((values[baseline,n],values[arm,n]))
    ratio=sum(values[baseline,n] for n in ids)/sum(values[arm,n] for n in ids)
    if all(values[baseline,n]==values[arm,n] for n in ids):
        return ratio,ratio,ratio
    rng=random.Random(961079)
    samples=[]
    for _ in range(1999):
        draw=[p for pairs in strata.values() for p in rng.choices(pairs,k=len(pairs))]
        samples.append(sum(r[0] for r in draw)/sum(r[1] for r in draw))
    samples.sort()
    return ratio,samples[49],samples[1949]

def summarize(folder,target):
    data=[]
    policy=json.loads((folder/'policy.json').read_text())
    for file in sorted(folder.glob('*-calls.tsv.gz')):
        section,part=file.name.split('-')[:2]
        rows=read(file)
        v,shape,hits=medians(rows)
        arms=sorted({r['arm'] for r in rows})
        if section.startswith('native'):
            threads=section[-1]
            base=f'e0-{threads}'
            if part=='holdout':
                for n,(bits,_) in shape.items():
                    selected=f"e{policy[threads]['choice'][str(bits)]}-{threads}"
                    v['frozen',n]=v[selected,n]
                    hits['frozen',n]=0
                arms.append('frozen')
        elif section=='reference':
            base='retained1'
        else:
            base='sieve'
        scopes=[('all',list(shape))]
        scopes += [(str(b),[n for n,(width,_) in shape.items() if width==b]) for b in sorted({b for b,_ in shape.values()})]
        scopes += [(s,[n for n,(_,kind) in shape.items() if kind==s]) for s in ('balanced','third')]
        for scope,ids in scopes:
            for arm in arms:
                rat,lo,hi=paired(ids,shape,v,base,arm)
                data.append(dict(section=section,panel=part,scope=scope,arm=arm,reference=base,inputs=len(ids),
                                 prefix_hits=sum(hits[arm,n] for n in ids),
                                 wall_us=f'{mean(v[arm,n] for n in ids):.3f}',
                                 ratio=f'{rat:.5f}',lo95=f'{lo:.5f}',hi95=f'{hi:.5f}'))
    save(target,list(data[0]),data)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('freeze','summary'))
    ap.add_argument('folder',type=Path)
    ap.add_argument('output',type=Path)
    a=ap.parse_args()
    (freeze if a.action=='freeze' else summarize)(a.folder,a.output)
