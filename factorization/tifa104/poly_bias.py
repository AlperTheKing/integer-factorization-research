"""Check the exact local SIQS valuation law and score the incomplete native intervals."""
import collections
import csv
from functools import cache
import gzip
import itertools
import math
from pathlib import Path
import sys

PRIMES=(2,3,5,7,11,13,17,19,23,29,31)
POWER_CAP=256
HEADER='n_hex bits halves polynomials distinct_a k min_a_penalty_bits max_a_penalty_bits max_half_abs_edge_bits complete_pairs first_smooth higher_score_smooth lower_score_smooth predicted_wins predicted_losses predicted_ties score_ties'.split()


@cache
def factors(a):
    values=[]
    p=2
    while p*p<=a:
        if a%p==0:
            values.append(p);a//=p
        else:
            p+=1
    if a>1: values.append(a)
    return tuple(values)


@cache
def roots(a,b,c,g,m):
    return tuple(x for x in range(m) if ((a*g*x+2*b)*g*x+c)%m==0)


def signature(a,b,c,g,lo,h):
    k=b*b-a*c
    scores=[];mean=0
    for p in PRIMES:
        v=0;expect=0;m=p
        while m<=POWER_CAP:
            rs=roots(a,b,c,g,m)
            if a%p==0:
                assert math.gcd(2*g*b,p)==1
                target=1
            elif g%p==0:
                assert p==2 and b%2==1
                target=2*sum((t*t-k)%m==0 for t in range(1,m,2))
            else:
                target=sum((t*t-k)%m==0 for t in range(m))
            assert len(rs)==target
            freq=sum((lo+h-1-r)//m-(lo-1-r)//m for r in rs)
            assert abs(freq-h*len(rs)/m)<=len(rs)+1e-9
            v+=freq;expect+=len(rs)/m
            m*=p
        scores.append(v);mean+=expect*math.log2(p)
    actual=sum(v*math.log2(p) for p,v in zip(PRIMES,scores))/h
    return scores,actual-mean


def compare(a,b):
    # Powers from the full periods cancel for two equally long intervals
    # of polynomials in the same (N,k,A) group.
    da=[u-v for u,v in zip(a,b)]
    x=math.prod(p**d for p,d in zip(PRIMES,da) if d>0)
    y=math.prod(p**(-d) for p,d in zip(PRIMES,da) if d<0)
    return (x>y)-(x<y)


def main(folder,output):
    with (folder/'halves.tsv').open() as f:
        halves=list(csv.DictReader(f,delimiter='\t'))
    bases={}
    with (folder/'stock.txt').open() as f:
        for l in f:
            if l.startswith('C '):
                _,nn,k,_,*fb=l.split()
                fb=tuple(map(int,fb))
                if nn in bases:assert bases[nn]==(int(k),fb)
                bases[nn]=int(k),fb
    smooth=collections.Counter()
    total=collections.Counter()
    with gzip.open(folder/'candidates.tsv.gz','rt') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            if r['stock']!='1':continue
            nn=r['n_hex'];key=nn,int(r['fill'])
            total[key]+=1
            v=abs(int(r['q_hex'],16));assert v
            prod=baseprod(bases[nn][1])
            while (t:=math.gcd(v,prod))>1:v//=t
            smooth[key]+=v==1
    with output.open('x') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(HEADER)
        for nn,records in itertools.groupby(halves,key=lambda r:r['n_hex']):
            group=list(records);n=int(nn,16);km,fb=bases[nn];K=km*n
            polys=collections.defaultdict(dict);aa=set();err=[]
            for r in group:
                a,b,c=(int(r[k+'_hex'],16) for k in ('a','b','c'))
                g=2 if r['q2']=='1' else 1
                assert b*b-a*c==K and math.gcd(a,2*K)==1
                ff=factors(a); assert len(ff)==len(set(ff)) and set(ff)<=set(fb) and all(pow(K%p,(p-1)//2,p)==1 for p in ff)
                aa.add(a)
                # Check every A-prime modulo p. Its unique root has one lift
                # among all p possibilities, even for p larger than the score cap.
                aroot_check(a,b,c,g)
                side,h=int(r['sign']),int(r['valid_bytes']); assert side in (-1,1)
                score,error=signature(a,b,c,g,0 if side==1 else -h,h)
                err.append(abs(error))
                fill=int(r['fill']);assert total[nn,fill]==int(r['stock_rows'])
                pk=(a,b,c,g);assert side not in polys[pk]
                polys[pk][side]=score,smooth[nn,fill],h
            pairno=first_y=selected_y=other_y=wins=losses=ties=scoreties=0
            for a in aa:
                complete=[]
                for (aa0,b,c,g),sides in polys.items():
                    if aa0!=a or set(sides)!={-1,1}:continue
                    ss,ys,hs=zip(*sides.values());assert hs[0]==hs[1]
                    complete.append(([u+v for u,v in zip(*ss)],sum(ys),sum(hs)))
                for left,right in zip(complete[::2],complete[1::2]):
                    assert left[2]==right[2]
                    cmp=compare(left[0],right[0])
                    pick,oth=(right,left) if cmp<0 else (left,right)
                    pairno+=1;first_y+=left[1];selected_y+=pick[1];other_y+=oth[1]
                    wins+=pick[1]>oth[1];losses+=pick[1]<oth[1];ties+=pick[1]==oth[1];scoreties+=cmp==0
            penalty=[sum(math.log2(p)/(p-1) for p in factors(a)) for a in aa]
            w.writerow([nn,n.bit_length(),len(group),len(polys),len(aa),km,
                        f'{min(penalty):.8f}',f'{max(penalty):.8f}',f'{max(err):.8f}',
                        pairno,first_y,selected_y,other_y,wins,losses,ties,scoreties])


@cache
def aroot_check(a,b,c,g):
    for p in factors(a):
        base,=roots(a,b,c,g,p)
        assert sum(((a*g*x+2*b)*g*x+c)%(p*p)==0 for x in range(base,p*p,p))==1


@cache
def baseprod(fb):return math.prod(fb)


if __name__=='__main__':main(*map(Path,sys.argv[1:]))
