"""Validate complete factor results, then summarize paired work and timing."""
import argparse
from pathlib import Path
from statistics import mean, median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cfrac104.bench_report import records, ratio_interval

SEEDS=(105311,105323)
BASE=('stock','classical','FLINT','PARI','disabled')
METHODS=(*BASE,*(f'{kind}-{den}' for den in (2,4,8) for kind in ('table','center','one','two')),
         *(f'independent-{den}' for den in (2,4,8)))
REPLAY=(*BASE,'two-2',*(f'{kind}-{b}' for kind in ('priority','chron') for b in (1,4,16)),
        *(f'independent-{den}' for den in (2,4,8)))
COUNTERS=('attempts','polys','positions','full_positions','survivors')


def load(manifest,raw,replay):
    methods=REPLAY if replay else METHODS
    seeds=(105389,105401) if replay else SEEDS
    inputs={}
    for r in records(manifest):
        key=tuple(int(r[k]) for k in ('seed','id','bits'))
        n,p,q=(int(r[k],16) for k in ('n_hex','p_hex','q_hex'))
        if n in inputs or p>=q or p*q!=n or n.bit_length()!=key[2]:
            raise ValueError('invalid prime-pair labels')
        inputs[n]=(key,p,q)
    if len(inputs)!=132 or {v[0] for v in inputs.values()}!={(s,i,72+i%33) for s in seeds for i in range(66)}:
        raise ValueError('wrong corpus')
    obs={}
    for r in records(raw):
        n,m=int(r['n_hex'],16),r['method']
        key,p,q=inputs[n]
        if m not in methods or (n,m) in obs or key!=tuple(int(r[k]) for k in ('seed','id','bits')):
            raise ValueError('duplicate or incorrect input/method row')
        if (p,q)!=tuple(int(r[k],16) for k in ('prime1_hex','prime2_hex')): raise ValueError('incorrect output')
        w,c=(tuple(int(x) for x in r[k].split(',')) for k in ('wall_ns','cpu_ns'))
        if len(w)!=6 or len(c)!=6 or min(w+c)<=0: raise ValueError('incomplete timings')
        a,pol,pos,full,surv=counts=tuple(int(r[k]) for k in COUNTERS)
        traced=m not in BASE[:4] and not m.startswith('independent-')
        if min(counts)<0 or pos>full or surv>pos or (not traced and any(counts)):
            raise ValueError(f'inconsistent work counts on {n:x} {m}')
        fallback=int(r['fallback'])
        if fallback not in (0,1): raise ValueError('invalid fallback code')
        if traced and not (a and (fallback or pol)):
            raise ValueError('missing traced invocation')
        if m=='disabled' or m.startswith('table-'):
            if pos!=full: raise ValueError('full sieve disagreement')
        if m.startswith(('center-','one-','two-')) and pos and pos>full//int(m[-1]):
            raise ValueError('visited more than requested fraction')
        obs[n,m]=(median(w)/1000,median(c)/1000,fallback,int(r['k']),counts)
    if len(obs)!=len(inputs)*len(methods): raise ValueError('incomplete methods')
    for n in inputs:
        if len({obs[n,m][3] for m in ('classical',*methods[4:])})!=1: raise ValueError('different multiplier')
        if obs[n,'disabled'][2]!=obs[n,'classical'][2]: raise ValueError('disabled kernel mismatch')
        for den in (2,4,8):
            if not replay and obs[n,f'table-{den}'][2]!=obs[n,f'independent-{den}'][2]:
                raise ValueError('ordinary table policy disagrees with independent kernel')
    return inputs,obs


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('manifest',type=Path)
    ap.add_argument('raw',type=Path)
    ap.add_argument('--replay',action='store_true')
    args=ap.parse_args()
    methods=REPLAY if args.replay else METHODS
    seeds=(105389,105401) if args.replay else SEEDS
    inputs,obs=load(args.manifest,args.raw,args.replay)
    groups={'all':list(inputs)}
    for s in seeds: groups[str(s)]=[n for n,(key,p,q) in inputs.items() if key[0]==s]
    for low,high in ((72,79),(80,87),(88,96),(97,104)):
        groups[f'{low}-{high}']=[n for n,(key,p,q) in inputs.items() if low<=key[2]<=high]
    print('# Wall and thread CPU times are means of six-run per-input medians in microseconds.')
    print('# Each speed ratio is control time divided by test time. Paired bootstrap intervals are pointwise.')
    controls=('classical','disabled','chron','twin') if args.replay else ('classical','disabled','center','table')
    print('group','method','n','wall_us','cpu_us',*(f'{k}_{v}' for k in controls for v in ('ratio','lo95','hi95')),
          'faster_than_classical','fallbacks','direct_on_misses_us',*COUNTERS,sep='\t')
    for name,ns in groups.items():
        for m in methods:
            w=[obs[n,m][0] for n in ns]
            refs=['classical','disabled']
            if args.replay:
                chronological='chron-'+m.split('-')[1] if m.startswith(('chron-','priority-')) else None
                refs.extend((chronological,'two-2'))
            else:
                refs+=['center-'+m[-1],'table-'+m[-1]] if '-' in m else [None,None]
            ratios=[]
            for ref in refs:
                if ref is None: ratios+=['-']*3
                else:
                    vals=[obs[n,ref][0] for n in ns]
                    lo,hi=ratio_interval(vals,w)
                    ratios.extend(f'{v:.4f}' for v in (mean(vals)/mean(w),lo,hi))
            direct_on_misses=mean(obs[n,'classical'][0] if obs[n,m][2] else obs[n,m][0] for n in ns)
            print(name,m,len(ns),f'{mean(w):.3f}',f'{mean(obs[n,m][1] for n in ns):.3f}',*ratios,
                  sum(obs[n,m][0]<obs[n,'classical'][0] for n in ns),sum(obs[n,m][2] for n in ns),
                  f'{direct_on_misses:.3f}',
                  *(sum(obs[n,m][4][j] for n in ns) for j in range(len(COUNTERS))),sep='\t')
        best=[min(obs[n,m][0] for m in ('classical',*methods[4:])) for n in ns]
        ref=[obs[n,'classical'][0] for n in ns]
        print(f'# {name} instantaneous hindsight choice {mean(best):.3f} us, reference/choice {mean(ref)/mean(best):.4f}')


if __name__=='__main__': main()
