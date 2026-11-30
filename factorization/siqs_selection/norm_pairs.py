"""Audit oriented partial products and a bounded fresh-point search on archived SIQS rows."""
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import itertools
import json
from math import gcd, isqrt, prod
from pathlib import Path

HERE=Path(__file__).resolve().parent
ARCH=HERE.parent/"reference104/wider_sign/mixed_partial_rows.tsv.gz"
HEIGHT=4


def decode(s):
    return {int(p):int(e) for p,e in (a.split(":") for a in s.split(",") if a)}


def data():
    out=defaultdict(list)
    with gzip.open(ARCH,"rt") as f:
        for a in csv.DictReader(f,delimiter="\t"):
            if a["bits"]!="96":continue
            n,k=int(a["n_hex"],16),int(a["k"]); u=int(a["raw_u"]); r=int(a["residual"])
            fac=decode(a["base_factors"]);tail=decode(a["residual_factors"])
            s=prod(p**e for p,e in fac.items())
            assert prod(p**e for p,e in tail.items())==r and u*u-k*n==r*s==int(a["value"])
            assert gcd(u*r,n)==1
            out[n,k].append((int(a["seq"]),int(a["positions"]),u,r,s,fac,tail))
    assert len(out)==16
    return {key:sorted(v) for key,v in out.items()}


def sum_factors(a,b):
    return Counter(a)+Counter(b)


def row_key(n,root,fac,index):
    square=prod(p**(e//2) for p,e in fac.items() if p>1)
    parity=0
    for p,e in fac.items():
        if e&1:parity|=1<<index[p]
    right=prod(p for p,e in fac.items() if e&1)
    z=root*pow(square,-1,n)%n
    assert (z*z-right)%n==0
    return parity,min(z,n-z)


class Basis:
    def __init__(self): self.pivots={}
    def add(self,value):
        while value:
            top=value.bit_length()-1
            if top not in self.pivots:
                self.pivots[top]=value
                return
            value^=self.pivots[top]
    def __len__(self):return len(self.pivots)


class SquareRoots:
    """Eliminate signed prime parity while retaining the normalized modular root."""
    def __init__(self,n,columns):
        self.n=n;self.pivots={};self.position=None
        self.inverse=[pow(abs(p),-1,n) for p in columns]
    def add(self,row,position):
        if self.position is not None:return
        mask,z=row
        while mask:
            top=mask.bit_length()-1
            if top not in self.pivots:
                self.pivots[top]=(mask,z)
                return
            other,root=self.pivots[top]
            both=mask&other
            z=z*root%self.n
            while both:
                bit=both&-both
                z=z*self.inverse[bit.bit_length()-1]%self.n
                both^=bit
            mask^=other
        assert z*z%self.n==1
        if z not in (1,self.n-1):self.position=position


def fresh_points(d,u,r,levels):
    for y in range(1,levels+1):
        target=isqrt(d*y*y) if d>0 else 0
        signs=(1,-1) if d>0 else (1,)
        for sign in signs:
            root=sign*u*y%r
            lo=target-(target-root)%r
            for x in (lo,lo+r):
                if gcd(x,y)==1:yield abs(x),y


def over_base(q,primes,product):
    rem=abs(q)
    if not rem:return None
    while rem>1:
        common=gcd(rem,product)
        if common==1:return None
        rem//=common
    fac={-1:1} if q<0 else {}
    rem=abs(q)
    for p in primes:
        if rem==1:break
        e=0
        while rem%p==0:e+=1;rem//=p
        if e:fac[p]=e
    assert rem==1
    return fac


def compositions(n,d,groups,index):
    count=Counter()
    for r,rows in groups.items():
        count["partial_occurrences"]+=len(rows);count["distinct_keys"]+=1
        if len(rows)>1:count["repeated_keys"]+=1
        if rows[0][-1]!={r:1}:
            count["composite_occurrences"]+=len(rows)
            count["repeated_composite_keys"]+=len(rows)>1
        for a,b in itertools.combinations(rows,2):
            u,v=a[2],b[2]
            g0,g1=gcd(r,u-v),gcd(r,u+v)
            if gcd(r,2*d)!=1:
                count["ramified_pairs"]+=1;continue
            assert gcd(g0,g1)==1 and g0*g1==r
            count["pairs"]+=1
            if 1<g0<r:
                count["mixed_crt_pairs"]+=1;continue
            sign=-1 if g0==r else 1
            count["equal_orientation" if sign==-1 else "opposite_orientation"]+=1
            assert (u*v+sign*d)%r==0 and (v+sign*u)%r==0
            X=(u*v+sign*d)//r;Y=(v+sign*u)//r;norm=a[4]*b[4]
            lhs=u*v*pow(r,-1,n)%n
            assert X*X-d*Y*Y==norm and X%n==lhs
            h=gcd(X,Y)
            assert h and norm%(h*h)==0 and gcd(h,n)==1
            count["nontrivial_content"]+=h>1;count["zero_radical_coefficient"]+=Y==0
            f=sum_factors(a[5],b[5])
            key=row_key(n,lhs,f,index)
            # Divide the actual factorization by the integer content squared.
            normalized=f.copy();rem=h
            for p in f:
                if p<=1:continue
                while rem%p==0:rem//=p;normalized[p]-=2
                assert normalized[p]>=0
            assert rem==1 and row_key(n,X//h,normalized,index)==key
            count["same_normalized_row"]+=1
    return count


def scan(n,k,rows):
    d=n*k
    primes=sorted({p for r in rows for p in r[5] if p>1})
    product=prod(primes)
    index={p:i for i,p in enumerate([-1,*primes])}
    grouped=defaultdict(list)
    for row in rows:
        if row[3]>1:grouped[row[3]].append(row)
    pairs=compositions(n,d,grouped,index)
    natural=set()
    for group in grouped.values():
        for a,b in itertools.combinations(group,2):
            r=a[3];natural.add(row_key(n,a[2]*b[2]*pow(r,-1,n)%n,sum_factors(a[5],b[5]),index))
    for row in rows:
        if row[3]==1:natural.add(row_key(n,row[2],row[5],index))
    cohorts={h:Counter() for h in (1,HEIGHT)}
    basis={h:Basis() for h in (0,1,HEIGHT)}
    winners={h:SquareRoots(n,[-1,*primes]) for h in basis}
    prices={}
    milestones={h:{} for h in basis}
    candidate_keys={h:set() for h in cohorts}
    seen={}
    for seq,position,u,r,s,pf,tail in rows:
        native=None
        if r==1:native=row_key(n,u,pf,index)
        elif r in seen:
            pu,pp=seen[r]
            native=row_key(n,u*pu*pow(r,-1,n)%n,sum_factors(pf,pp),index)
        if native is not None:
            for h,b in basis.items():
                b.add(native[0]);winners[h].add(native,position)
        if r>1 and r not in seen:
            seen[r]=(u,pf)
            reserved={abs(z[2]) for z in grouped[r]}
            cache={}
            for h in cohorts:
                c=cohorts[h]
                if tail!={r:1} or gcd(r,2*d)!=1:continue
                c["anchors"]+=1
                points=set(fresh_points(d,u,r,h))
                points.discard((abs(u),1))
                produced=False
                for x,y in sorted(points):
                    c["points"]+=1
                    v=x*x-d*y*y
                    assert v%r==0
                    q=v//r
                    if (x,y) not in cache:cache[x,y]=over_base(q,primes,product)
                    f=cache[x,y]
                    if f is None:continue
                    c["smooth_quotients"]+=1
                    if gcd(n,x)!=1:
                        c["nonunit_points"]+=1;continue
                    if y==1 and x in reserved:
                        c["seen_elsewhere_as_original_point"]+=1;continue
                    lhs=u*x*pow(r,-1,n)%n
                    z=row_key(n,lhs,sum_factors(pf,f),index)
                    if z in natural:
                        c["already_natural_row"]+=1;continue
                    if z in candidate_keys[h]:
                        c["duplicate_generated_row"]+=1;continue
                    candidate_keys[h].add(z)
                    c["distinct_added_rows"]+=1;produced=True
                    c["from_terminal_singleton"]+=len(grouped[r])==1
                    basis[h].add(z[0])
                    winners[h].add(z,position)
                c["yielding_anchors"]+=produced
        prices[position]={h:cohorts[h]["points"] for h in cohorts}
        for h,b in basis.items():
            for target in (64,96,128,160):
                if len(b)>=target:milestones[h].setdefault(target,position)
    return dict(n_hex=f"{n:x}",k=k,observed_base_primes=len(primes),pairs=dict(pairs),
                scans={str(h):dict(c) for h,c in cohorts.items()},
                final_ranks={str(h):len(b) for h,b in basis.items()},rank_positions=milestones,
                first_productive={str(h):v.position for h,v in winners.items()},
                points_through_first={str(h):prices[v.position][h] for h,v in winners.items() if h and v.position is not None})


def main():
    data_=data()
    streams=[scan(n,k,rows) for (n,k),rows in data_.items()]
    external=ARCH.parent/"mixed_partial_summary.tsv"
    with external.open() as f:
        baseline={r["n_hex"]:r for r in csv.DictReader(f,delimiter="\t") if r["bits"]=="96" and r["mode"]=="private"}
    for a in streams:
        sign="positive" if a["k"]>0 else "negative"
        assert a["first_productive"]["0"]==int(baseline[a["n_hex"]][sign])
    total={}
    for label,chosen in (("positive",[a for a in streams if a["k"]>0]),
                         ("negative",[a for a in streams if a["k"]<0]),("all",streams)):
        p=Counter();counts={h:Counter() for h in ("1",str(HEIGHT))}
        for a in chosen:
            p.update(a["pairs"])
            for h in counts:counts[h].update(a["scans"][h])
        performance={h:dict(positions=sum(s["first_productive"][h] for s in chosen),
                            earlier=sum(s["first_productive"][h]<s["first_productive"]["0"] for s in chosen),
                            quotient_tests=sum(s["points_through_first"][h] for s in chosen) if h!="0" else 0) for h in ("0","1",str(HEIGHT))}
        total[label]=dict(pairs=dict(p),scans={h:dict(c) for h,c in counts.items()},first_productive=performance)
    result=dict(source_sha256=hashlib.sha256(ARCH.read_bytes()).hexdigest(),prior_endpoint_sha256=hashlib.sha256(external.read_bytes()).hexdigest(),heights=[1,HEIGHT],streams=streams,total=total)
    (HERE/"norm_audit.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(total,indent=2))


if __name__=="__main__":main()
