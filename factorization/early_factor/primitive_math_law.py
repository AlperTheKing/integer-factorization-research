"""Exact finite order laws for all eight dense, promoted, and rescued scalar masks."""
from collections import Counter, defaultdict
from functools import cache
from fractions import Fraction
from itertools import product
from math import gcd,prod
import json
from pathlib import Path
from primitive_math import HERE,K,GRID,RAYS,L,M,packed,params
from math_coverage import PARI_LIB,Pari,divisor_weights,population,random_split,trace,trace_grid,write

def plans():
    small,_,simple,pairs,*_=packed()
    _,_,_,odd,c=params(K)
    scaled=[(a*c[K//max(a,b)],b*c[K//max(a,b)]) for a,b in RAYS]
    return [(a+r,r,e,g) for a,e,g in (("dense",1,GRID),("global",L,RAYS),("scaled",odd,scaled)) for r in ("65","N")] + [
           ("prime255","65",small,simple),("paired201","65",small,sorted(pairs+[(0,1)])),
           ("paired_short","65",json.loads((HERE/"primitive_math_degree.json").read_text())["paired201"]["minimum"],sorted(pairs+[(0,1)]))]

def masks(weights,h,s,e,grid):
    f=gcd(h,e);image=h//f
    slots=defaultdict(int)
    for idx,(i,j) in enumerate(grid):
        for degree in (i*s-j,i*s+j):
            slots[f*gcd(image,degree)]|=1<<idx
    result={}
    for order,weight in weights:
        mask=0
        for multiple,flag in slots.items():
            if multiple%order==0:mask|=flag
        result[order]=mask
    return result

def timefree(cases,ids,ps):
    cost=sum(cases[i]["wall"] for i in ids)
    return cost/(cost-sum(cases[i]["wall"]*float(ps.get(i,0)) for i in ids))

def integers(n,s,e,grid):
    h=pow(2,M*e,n)
    t=(h+pow(h,-1,n))%n
    baby=trace_grid(t,n)
    giant=trace_grid(trace(s,t,n),n)
    return [gcd(giant[i]-baby[j],n) for i,j in grid]

def main():
    schemes=plans();cases=population()
    targets={i:c for i,c in cases.items() if 128<=c["operand"].bit_length()<=256}
    oracle=Pari(PARI_LIB)
    @cache
    def weights(p,sign):
        h=(p-sign)//gcd(M,p-sign)
        fac=oracle.factors(h) if h>1 else []
        return h,divisor_weights(fac)
    rows=[];summary=[];all_probabilities={};actual={}
    original_best={}
    try:
        for ident,c in sorted(targets.items()):
            n=c["operand"]; ps=sorted(c["fac"]);assert all(c["fac"][p]==1 for p in ps)
            grids={};base_cases={}
            for scheme,key,e,grid in schemes:
                s=n if key=="N" else 65
                old,new,full={},{},{}
                for p,sign in product(ps,(1,-1)):
                    h,wy=weights(p,sign)
                    for name,exp,coords in (("dense"+key,1,GRID),(scheme,e,grid)):
                        tag=(p,sign,name)
                        if tag not in grids:grids[tag]=masks(wy,h,s,exp,coords)
                    before=grids[p,sign,"dense"+key]; after=grids[p,sign,scheme]
                    x=Counter();y=Counter();xy=Counter()
                    for order,freq in wy:
                        # A fully promoted miss cannot hide an unpromoted local hit.
                        assert after[order] or not before[order]
                        x[before[order]]+=freq;y[after[order]]+=freq
                        xy[(before[order],after[order])]+=freq
                    old[p,sign]=(h,None,x);new[p,sign]=(h,None,y);full[p,sign]=(h,None,xy)
                def probe(laws,signs):
                    return random_split([laws[p,sgn] for p,sgn in zip(ps,signs)])
                options=list(product((1,-1),repeat=len(ps)))
                # Prefer + on ties by ordering, preserving deterministic witnesses.
                signs=max(options,key=lambda a:probe(full,a))
                fused=probe(full,signs);direct=probe(old,signs);fast=probe(new,signs)
                assert fused>=max(direct,fast)
                all_probabilities[ident,scheme]=fused
                if key not in base_cases:base_cases[key]=integers(n,s,1,GRID)
                dense=base_cases[key];new_g=integers(n,s,e,grid)
                old_hit=any(1<d<n for d in dense)
                fast_hit=any(1<d<n for d in new_g)
                if old_hit and not fast_hit:
                    assert any(d==n for d in new_g)
                hit=fast_hit or old_hit
                actual[ident,scheme]=hit
                rows.append(dict(id=ident,scheme=scheme,local_factors=len(ps),fixed_base_split=int(hit),
                                 fixed_promoted_split=int(fast_hit),fixed_dense_split=int(old_hit),
                                 fixed_saturated_terms=sum(d==n for d in new_g),
                                 oracle_signs=",".join(map(str,signs)),union_probability=str(fused),
                                 promoted_probability_same_signs=str(fast),dense_probability_same_signs=str(direct)))
    finally:oracle.lib.pari_close()
    for panels in ("op","qr","st","opqrst"):
        ids=[i for i in cases if i[0] in panels]
        for scheme,key,e,grid in schemes:
            probs={i:all_probabilities[i,scheme] for i in ids if i in targets}
            q4={i:1-(1-v)**4 for i,v in probs.items()}
            summary.append(dict(panels=panels,scheme=scheme,terms=len(grid),inputs=len(ids),eligible=len(probs),
                                fixed_splits=sum(actual[i,scheme] for i in probs),
                                uniform_1_expected=float(sum(probs.values())),
                                uniform_4_expected=float(sum(q4.values())),free_4_ratio=timefree(cases,ids,q4)))
    write("primitive_math_cases.tsv",rows);write("primitive_math_summary.tsv",summary)
    for r in summary:
        if r["panels"]=="opqrst":print(r["scheme"],r["fixed_splits"],r["uniform_4_expected"],r["free_4_ratio"])

if __name__=="__main__":main()
