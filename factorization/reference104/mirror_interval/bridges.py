"""Find the smallest prime-size threshold for crossing the two observed SIQS slopes."""
import argparse
from bisect import bisect_left
from collections import defaultdict
import csv
from itertools import accumulate
from pathlib import Path
import subprocess
import tempfile
from bounded import first_split, peel, read_rows, square_tail


def minimum_bridge(n, rows, frames, base):
    ends=list(accumulate(f[1] for f in frames))
    slopes={m:i for i,m in enumerate(dict.fromkeys(d*a for _,_,d,a,_,_ in frames))}
    assert len(slopes)==2
    width=frames[0][1]
    occurrences=defaultdict(int)
    tagged=[]
    for pos,_,odd in rows:
        f=frames[bisect_left(ends,pos)]
        group=slopes[f[2]*f[3]]
        tagged.append((pos,group,odd))
        for p in odd:
            if p>width:
                occurrences[p] |= 1<<group
    candidates=[width]+sorted(p for p,groups in occurrences.items() if groups==3)
    cache={}
    def rank(i):
        if i not in cache:
            bound=candidates[i]
            transformed=[(pos,group,tuple(p+(group<<17) if p>bound else p for p in odd))
                         for pos,group,odd in tagged]
            core=peel(transformed,base)
            cache[i]=first_split(n,core,frames)
        return cache[i]
    lo,hi=0,len(candidates)-1
    if rank(hi)[1]==0:
        return len(candidates)-1,None
    while lo<hi:
        mid=(lo+hi)//2
        if rank(mid)[1]:
            hi=mid
        else:
            lo=mid+1
    depth,first,factor,witness=rank(lo)
    if lo:
        assert not rank(lo-1)[1]
    return len(candidates)-1,(lo,candidates[lo],depth,first,factor,witness)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sieve',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    cases,labels,frames=square_tail.load()
    args.output.mkdir(parents=True,exist_ok=True)
    with (args.output/'groups.tsv').open() as f:
        expected={int(r['n_hex'],16):int(r['first']) for r in csv.DictReader(f,delimiter='\t') if r['policy']=='global'}
    with tempfile.TemporaryFile('w+') as trace,(args.output/'bridges.tsv').open('w') as out:
        subprocess.run([args.sieve.resolve()],input=frames,stdout=trace,text=True,check=True)
        trace.seek(0)
        w=csv.writer(out,delimiter='\t',lineterminator='\n')
        w.writerow('n_hex scope last_position candidate_primes merged_primes largest_merged_or_width nullity first factor_hex'.split())
        for n,rows in read_rows(trace,cases):
            if n.bit_length()!=120:
                continue
            _,primes,_,polys=cases[n]
            total=sum(h[1] for h in polys)
            for label,stop in [('window',total),('earliest',expected[n])]:
                if not stop:
                    continue
                candidates,result=minimum_bridge(n,[r for r in rows if r[0]<=stop],polys,set(primes)|{-1})
                if result:
                    merged,threshold,depth,first,factor,_=result
                    assert first<=stop and factor in labels[n]
                    if label=='earliest': assert first==stop
                    w.writerow([f'{n:x}',label,stop,candidates,merged,threshold,depth,first,f'{factor:x}'])
                else:
                    assert expected[n]==0
                    w.writerow([f'{n:x}',label,stop,candidates,'-','-',0,0,'-'])
if __name__=='__main__':
    main()
