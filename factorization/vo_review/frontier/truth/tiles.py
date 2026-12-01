"""Decompose missed small-prime score on recorded eligible rows, with exact tile replay."""
import argparse
import csv
import gzip
from collections import Counter,defaultdict
from pathlib import Path


def tile_depths(primes, a, k):
    # The two default tile periods use at most five primes each, drawn in order.
    selected = [p for p in primes if p>2 and a%p and k%p][:16]
    depths = {2:5}
    used = 0
    for initial in (16,1):
        period=initial
        for _ in range(5):
            if used==len(selected): break
            p=selected[used]
            depth=2 if p<=5 and period*p*p<=2520 else 1
            if period*p**depth>2520: break
            depths[p]=depth
            period*=p**depth
            used+=1
    return depths


def main(capture, truth):
    base=defaultdict(list)
    with (capture/'bases.tsv').open() as f:
        for r in csv.DictReader(f,delimiter='\t'):
            i,p,w=(int(r[k]) for k in ('index','p','weight'))
            if p>1: base[int(r['idx'])].append((i,p,w))
    eligible=defaultdict(list)
    with gzip.open(truth/'eligible.tsv.gz','rt') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            eligible[int(r['idx']),int(r['ordinal'])].append(r)
    totals=defaultdict(Counter)
    with gzip.open(capture/'polys.tsv.gz','rt') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            idx,ordn,a,k,sstart=(int(r[k]) for k in ('idx','ordinal','a','k','sieve_start'))
            tile=bytes.fromhex(r['tile'])
            small={p:(1 if p==2 else w) for i,p,w in base[idx] if i<sstart}
            depths=tile_depths(small,a,k)
            va={}
            for p in small:
                n=2*a
                va[p]=0
                while n%p==0:
                    n//=p
                    va[p]+=1
            for row in eligible[idx,ordn]:
                pos,raw=int(row['pos']),int(row['raw'])
                valuation={}
                for term in row['exponents'].split(','):
                    p,e=map(int,term.split('^'))
                    if p in small: valuation[p]=e-va[p]
                slab=dyadic=first=unpainted_power=painted_power=0
                for p,e in valuation.items():
                    assert e>=0
                    if e==0: continue
                    depth=depths.get(p,0);weight=small[p]
                    slab+=weight*min(e,depth)
                    if p==2: dyadic+=max(0,e-depth)
                    elif depth: painted_power+=weight*max(0,e-depth)
                    else:
                        first+=weight
                        unpainted_power+=weight*(e-1)
                assert slab==tile[pos], (idx,ordn,pos,slab,tile[pos])
                for group in ('all',str(idx)):
                    counts=totals[group,row['class']]
                    counts['validated']+=1
                    if raw>=128: continue
                    counts['low']+=1
                    for name,credit in [('first_untiled',first),('power_untiled',unpainted_power),('power_tiled',painted_power),('dyadic',dyadic),
                                        ('untiled_all_powers',first+unpainted_power),
                                        ('small_repetitions_only',unpainted_power+painted_power+dyadic),
                                        ('all_small',first+unpainted_power+painted_power+dyadic)]:
                        counts[name]+=int(raw+credit>=128)
    with (truth/'tile_attribution.tsv').open('w') as f:
        out=csv.writer(f,delimiter='\t',lineterminator='\n')
        fields=['validated','low','first_untiled','power_untiled','power_tiled','dyadic',
                'untiled_all_powers','small_repetitions_only','all_small']
        out.writerow(['idx','class',*fields])
        for (idx,cl),counts in sorted(totals.items()):
            out.writerow([idx,cl,*(counts[k] for k in fields)])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('capture',type=Path)
    ap.add_argument('truth',type=Path)
    args=ap.parse_args()
    main(args.capture,args.truth)
