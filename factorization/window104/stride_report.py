"""Check all labeled outputs and matched kernel trajectories; summarize complete service times."""
import argparse
from pathlib import Path
from statistics import mean,median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cfrac104.bench_report import records,ratio_interval

COUNTERS=('attempts','polys','selected','painted','candidates')
BASE=('classical','disabled','stock','even-dense','even-compressed','odd-dense','odd-compressed',
      'v4-dense','v4-compressed','v5-dense','v5-compressed')
FOLLOWUP=('classical','disabled','even-dense','even-compressed','even-inplace','odd-compressed',
          'odd-inplace','every2','every4','every8','every4-dense')


def summarize(manifest, raw, followup):
    seeds=(105353,105359) if followup else (105337,105349)
    methods=FOLLOWUP if followup else BASE
    inputs={}
    for r in records(manifest):
        n,p,q=(int(r[k],16) for k in ('n_hex','p_hex','q_hex'))
        key=tuple(int(r[k]) for k in ('seed','id','bits'))
        if n in inputs or p>=q or p*q!=n or n.bit_length()!=key[2]:
            raise ValueError('bad product or duplicate')
        inputs[n]=key,p,q
    if len(inputs)!=132 or {v[0] for v in inputs.values()}!={(s,i,72+i%33) for s in seeds for i in range(66)}:
        raise ValueError('unexpected panel')
    observations={}
    for r in records(raw):
        n,m=int(r['n_hex'],16),r['method']
        key,p,q=inputs[n]
        if m not in methods or (n,m) in observations or key!=tuple(int(r[k]) for k in ('seed','id','bits')):
            raise ValueError('bad measurement')
        if (p,q)!=tuple(int(r[k],16) for k in ('prime1_hex','prime2_hex')):
            raise ValueError('incorrect output pair')
        w,c=(list(map(int,r[k].split(','))) for k in ('wall_ns','cpu_ns'))
        if len(w)!=6 or len(c)!=6 or min(w+c)<=0: raise ValueError('incomplete measurement')
        count=tuple(int(r[k]) for k in COUNTERS)
        if min(count)<0 or count[2]>count[3]: raise ValueError('invalid work')
        observations[n,m]=(median(w)/1000,median(c)/1000,int(r['fallback']),int(r['k']),count,r.get('digest'))
    if len(observations)!=len(inputs)*len(methods): raise ValueError('missing rows')
    pairs=([('even-dense','even-compressed'),('even-dense','even-inplace'),
            ('odd-compressed','odd-inplace'),('every4-dense','every4')] if followup else
           [(family+'-dense',family+'-compressed') for family in ('even','odd','v4','v5')])
    for n in inputs:
        for a,b in pairs:
            x,y=(observations[n,m] for m in (a,b))
            if x[2:4]!=y[2:4] or x[4][:3]!=y[4][:3] or x[4][4:]!=y[4][4:] or x[5]!=y[5]:
                raise ValueError(f'divergent paths on {n:x} for {a}, {b}')
    groups={'all':list(inputs)}
    groups.update({str(seed):[n for n,(key,p,q) in inputs.items() if key[0]==seed] for seed in seeds})
    for lo,hi in ((72,79),(80,87),(88,96),(97,104)):
        groups[f'{lo}-{hi}']=[n for n,(key,p,q) in inputs.items() if lo<=key[2]<=hi]
    print('group','method','n','wall_us','cpu_us','classical_ratio','lo95','hi95','disabled_ratio','fallbacks',*COUNTERS,sep='\t')
    for name,ns in groups.items():
        ref=[observations[n,'classical'][0] for n in ns]
        disabled=mean(observations[n,'disabled'][0] for n in ns)
        for m in methods:
            rr=[observations[n,m] for n in ns]
            wall=[r[0] for r in rr]
            lo,hi=ratio_interval(ref,wall)
            values=[mean(wall),mean(r[1] for r in rr),mean(ref)/mean(wall),lo,hi,disabled/mean(wall)]
            print(name,m,len(ns),*(f'{v:.4f}' for v in values),sum(r[2] for r in rr),
                  *(sum(r[4][j] for r in rr) for j in range(len(COUNTERS))),sep='\t')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('manifest',type=Path)
    ap.add_argument('raw',type=Path)
    ap.add_argument('--followup',action='store_true')
    args=ap.parse_args()
    summarize(args.manifest,args.raw,args.followup)
