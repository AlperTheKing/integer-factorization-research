"""Verify the entire preregistered matrix and report matched complete-service timings."""
import argparse
from pathlib import Path
from statistics import mean, median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cfrac104.bench_report import records, ratio_interval

SEEDS=(105211,105223)
FAMILIES=('odd','both','dyad')
METHODS=['stock','classical','FLINT','PARI']+[name+str(t) for t in (0,2) for name in
          ('base','odd-direct','odd-opt','both-direct','both-opt','dyad-direct','dyad-opt')]
COUNTERS=('attempts','polys','positions','survivors')


def load(manifest,raw):
    inputs={}
    for r in records(manifest):
        seed,i,b=(int(r[k]) for k in ('seed','id','bits'))
        n,p,q=(int(r[k],16) for k in ('n_hex','p_hex','q_hex'))
        if seed not in SEEDS or i not in range(66) or b!=72+i%33 or p*q!=n or p>=q or n.bit_length()!=b or n in inputs:
            raise ValueError('invalid case')
        inputs[n]=seed,i,b,p,q
    if len(inputs)!=132 or len({v[:2] for v in inputs.values()})!=132:
        raise ValueError('incomplete or duplicate manifest')
    obs={}
    for r in records(raw):
        n,m=int(r['n_hex'],16),r['method']
        seed,i,b,p,q=inputs[n]
        if m not in METHODS or (n,m) in obs or tuple(int(r[k]) for k in ('seed','id','bits'))!=(seed,i,b):
            raise ValueError('unexpected or repeated measurement')
        if tuple(int(r[k],16) for k in ('prime1_hex','prime2_hex'))!=(p,q):
            raise ValueError('factor mismatch')
        w,c=(list(map(int,r[k].split(','))) for k in ('wall_ns','cpu_ns'))
        if min(w+c)<=0 or len(w)!=6 or len(c)!=6:
            raise ValueError('invalid timing samples')
        counts=tuple(int(r[k]) for k in COUNTERS)
        k,back=int(r['k']),int(r['fallback'])
        if min(counts)<0 or back not in (0,1) or (m in METHODS[:4] and any(counts)):
            raise ValueError('invalid counters')
        obs[n,m]=(median(w)/1000,median(c)/1000,back,k,counts)
    if len(obs)!=len(inputs)*len(METHODS):
        raise ValueError('incomplete measurements')
    for n in inputs:
        for m in METHODS[4:]:
            if obs[n,m][3]!=obs[n,'classical'][3]:
                raise ValueError(f'multiplier mismatch {n:x} {m}')
        if obs[n,'base0'][2]!=obs[n,'classical'][2]:
            raise ValueError(f'disabled fallback mismatch {n:x}')
        for t in ('0','2'):
            for f in FAMILIES:
                d,o=obs[n,f+'-direct'+t],obs[n,f+'-opt'+t]
                if d[2:]!=o[2:]:
                    raise ValueError(f'direct/optimized deterministic mismatch {n:x} {f} {t}: {d[2:]} {o[2:]}')
    return inputs,obs


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('manifest',type=Path)
    ap.add_argument('raw',type=Path)
    args=ap.parse_args()
    inputs,obs=load(args.manifest,args.raw)
    groups=[('all',list(inputs))]+[(str(s),[n for n,v in inputs.items() if v[0]==s]) for s in SEEDS]
    for lo,hi in ((72,79),(80,87),(88,96),(97,104)):
        groups.append((f'{lo}-{hi}',[n for n,v in inputs.items() if lo<=v[2]<=hi]))
    groups.extend((str(b),[n for n,v in inputs.items() if v[2]==b]) for b in range(72,105))
    print('# Equal-weighted means of per-input medians, in microseconds. Ratios are reference / method.')
    print('# Intervals are pointwise paired input bootstrap intervals for the 7 larger groups; width rows contain four inputs.')
    print('group','method','n','wall_us','cpu_us','classical_ratio','lo95','hi95','base_ratio','base_lo95','base_hi95','direct_ratio','direct_lo95','direct_hi95',
          'fallbacks',*COUNTERS,sep='\t')
    for g,ns in groups:
        ref=[obs[n,'classical'][0] for n in ns]
        for m in METHODS:
            ws=[obs[n,m][0] for n in ns]
            w=mean(ws)
            lo,hi=ratio_interval(ref,ws) if len(ns)>4 else (None,None)
            base='base'+m[-1] if m[-1].isdigit() else 'base0'
            d=m.replace('-opt','-direct') if '-opt' in m else None
            base_wall=[obs[n,base][0] for n in ns]
            direct_wall=[obs[n,d][0] for n in ns] if d else []
            def interval(a):
                return [f'{x:.4f}' for x in ratio_interval(a,ws)] if len(ns)>4 and a else ['-','-']
            print(g,m,len(ns),f'{w:.3f}',f'{mean(obs[n,m][1] for n in ns):.3f}',f'{mean(ref)/w:.4f}',
                  f'{lo:.4f}' if lo is not None else '-',f'{hi:.4f}' if hi is not None else '-',
                  f'{mean(base_wall)/w:.4f}',*interval(base_wall),
                  f'{mean(direct_wall)/w:.4f}' if d else '-',*interval(direct_wall),sum(obs[n,m][2] for n in ns),
                  *(sum(obs[n,m][4][i] for n in ns) for i in range(4)),sep='\t')

        if len(ns)>4:
            available=['classical',*METHODS[4:]]
            best=[min(obs[n,m][0] for m in available) for n in ns]
            print(f'# {g} hindsight instantaneous choice of fastest measured MPQS variant including classical, '
                  f'{mean(best):.3f} us, classical/choice {mean(ref)/mean(best):.4f}')


if __name__=='__main__':
    main()
