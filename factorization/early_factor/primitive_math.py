"""Ray compression, selective dense recovery and an exact edge cover for stride 65."""
from collections import Counter, defaultdict
import csv
import json
from math import gcd, isqrt, lcm, prod
from pathlib import Path

HERE=Path(__file__).resolve().parent
K=32
GRID=[(i,j) for i in range(K+1) for j in range(K+1) if i+j]
RAYS=[(i,j) for i,j in GRID if gcd(i,j)==1]
L=lcm(*range(1,K+1))
M=lcm(*range(1,257))
U=2*K*(K+1)

def prime(n):
    return n>=2 and all(n%d for d in range(2,isqrt(n)+1))

def max_power(p,bound):
    v=p
    while v*p<=bound:v*=p
    return v

def packed():
    primes=[p for p in range(2,U+1) if prime(p)]
    small=prod(max_power(p,U) for p in primes if p<=isqrt(U))
    large=[p for p in primes if p>isqrt(U)]
    label=[0]*(U+1)
    for p in large:
        for n in range(p,U+1,p):
            assert label[n]==0
            label[n]=p
    graph={p:set() for p in large}
    singleton=defaultdict(list);two=defaultdict(list)
    simple=[]
    for i,j in GRID:
        a,b=abs(i*(2*K+1)-j),i*(2*K+1)+j
        left,right=label[a],label[b]
        if a in graph or b in graph or (i,j)==(0,1):simple.append((i,j))
        for p in (left,right):
            if p:singleton[p].append((i,j))
        if left and right and left!=right:
            graph[left].add(right);graph[right].add(left)
            two[tuple(sorted((left,right)))].append((i,j))
    edges=sum(map(len,graph.values()))//2
    matching=[];unmatched=[]
    while graph:
        v=min(graph,key=lambda p:(len(graph[p]),p))
        assert len(graph[v])<=1,"leaf proof only works when the graph fully peels"
        if graph[v]:
            u,=graph[v]
            matching.append(tuple(sorted((v,u))))
            remove={v,u}
        else:
            unmatched.append(v)
            remove={v}
        for x in remove:
            for y in graph[x]-remove:graph[y].remove(x)
            del graph[x]
    selected=[min(two[matched]) for matched in matching]+[min(singleton[x]) for x in unmatched]
    assert len(selected)==len(set(selected))==len(large)-len(matching)
    covered={p for i,j in selected for p in (label[abs(i*(2*K+1)-j)],label[i*(2*K+1)+j]) if p}
    assert covered==set(large)
    return small,large,simple,sorted(selected),edges,matching,unmatched

def params(k):
    grid=[(i,j) for i in range(k+1) for j in range(k+1) if i+j]
    rays=[(a,b) for a,b in grid if gcd(a,b)==1]
    common=lcm(*range(1,k+1))
    # A general reduced promotion chooses the largest divisor of L up to k
    # whose removal still leaves a bounded multiple on every ray.
    levels={k//max(a,b) for a,b in rays}
    for factor in range(k,0,-1):
        if common%factor:continue
        e=common//factor
        multiples={d:lcm(*range(1,d+1))//gcd(lcm(*range(1,d+1)),e) for d in levels}
        if all(c<=d for d,c in multiples.items()):break
    return grid,rays,common,e,multiples

def values(n,h,s,grid):
    # Evaluate independently with modular powers and inverses, without Lucas recurrences.
    cap=max(max(pair) for pair in grid)
    x=[pow(h,i*s,n) for i in range(cap+1)]
    y=[pow(h,j,n) for j in range(cap+1)]
    tx=[(r+pow(r,-1,n))%n for r in x]
    ty=[(r+pow(r,-1,n))%n for r in y]
    return {pair:(tx[pair[0]]-ty[pair[1]])%n for pair in grid}

def inspect(n,h,s,grid,rays,e,c_for):
    dense=values(n,h,s,grid)
    dense_proper={g for v in dense.values() if 1<(g:=gcd(v,n))<n}
    reps={ray:(ray[0]*c_for(ray),ray[1]*c_for(ray)) for ray in rays}
    promoted=values(n,pow(h,e,n),s,list(reps.values()))
    saturated=[];proper=set()
    for ray,pair in reps.items():
        g=gcd(promoted[pair],n)
        for i,j in grid:
            if (i//gcd(i,j),j//gcd(i,j))==ray:
                d=gcd(dense[i,j],n)
                # This is stronger than the radical containment needed for selective rescue.
                assert g%d==0
        if g==n:saturated.append(ray)
        elif g>1:proper.add(g)
    need_rescue=not proper and bool(saturated)
    if need_rescue:
        for a,b in saturated:
            for k in range(1,max(max(pair) for pair in grid)//max(a,b)+1):
                d=gcd(dense[k*a,k*b],n)
                if 1<d<n:proper.add(d)
    assert not dense_proper or proper
    return dense_proper,proper,need_rescue,len(saturated),[gcd(v,n) for v in promoted.values()]

def finite():
    count=Counter()
    for k in (2,3,4,5,6):
        grid,rays,l,e,scales=params(k)
        for n in range(3,200,2):
            if prime(n):continue
            for h in set((2%n,7%n)):
                if gcd(h,n)!=1:continue
                for s in (n,2*k+1):
                    for code,power,c_for in (("global",l,lambda _:1),("scaled",e,lambda x:scales[k//max(x)])):
                        original,after,rescue,_,found=inspect(n,h,s,grid,rays,power,c_for)
                        count[code+"_checks"]+=1
                        count[code+"_original_proper"]+=bool(original)
                        count[code+"_new_proper"]+=bool(after and not original)
                        count[code+"_rescued_original"]+=bool(original and rescue)
                        count[code+"_repeated_prime_moduli"]+=any(n%(p*p)==0 for p in range(2,isqrt(n)+1) if prime(p))
    return dict(count)

def witness():
    p,q=32077,22501
    assert prime(p) and prime(q)
    g1,g2=pow(2,M,p),pow(2,M,q)
    assert g1!=1 and pow(g1,3,p)==1 and g2!=1 and pow(g2,5,q)==1
    _,_,full_exponent,odd,degrees=params(32)
    results=[]
    for n in (p*q,3**13):
        h=pow(2,M,n)
        for mode,power,c_for in (("global",full_exponent,lambda _:1),("scaled",odd,lambda x:degrees[32//max(x)])):
            original,after,rescue,saturated,found=inspect(n,h,n,GRID,RAYS,power,c_for)
            assert original and rescue and saturated==len(RAYS) and set(found)=={n} and after==original
            results.append(dict(n=n,mode=mode,saturated_rays=saturated,dense_divisors=sorted(original)))
        small,large,simple,optimal,*_=packed()
        for label,sel in (("classic255",simple),("classic200",optimal)):
            expanded=values(n,pow(h,small,n),65,sel)
            assert {gcd(v,n) for v in expanded.values()}=={n}
            original=values(n,h,65,GRID)
            proper=sorted({d for v in original.values() if 1<(d:=gcd(v,n))<n})
            assert proper
            results.append(dict(n=n,mode=label,saturated_terms=len(sel),dense_divisors=proper))
    return results

def main():
    small,large,simple,optimal,edges,matching,unmatched=packed()
    _,_,full,reduced,multiples=params(K)
    assert full==L and reduced==L//32 and len(RAYS)==649
    by_length=Counter(K//max(a,b) for a,b in RAYS)
    for D in by_length:
        assert multiples[D]==1<<(D.bit_length()-1)
    assert len(simple)==255 and len(optimal)==200 and len(large)==304
    for reps in (simple,optimal):
        for t in range(1,U+1):
            projected=t//gcd(t,small)
            assert any((i*65-j)%projected==0 or (i*65+j)%projected==0 for i,j in reps)
    with (HERE/"primitive_math_packing.tsv").open("w") as f:
        writer=csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow(("i","j","degree_low","degree_high","prime_low","prime_high","simple","minimum_cover"))
        for i,j in sorted(set(simple)|set(optimal)):
            a,b=abs(65*i-j),65*i+j
            pa=next((p for p in large if a%p==0),0)
            pb=next((p for p in large if b%p==0),0)
            writer.writerow((i,j,a,b,pa,pb,int((i,j) in simple),int((i,j) in optimal)))
    table=sorted(set(optimal)|{(0,1)})
    assert len(table)==201
    rust=["// Generated from the exact 200-row edge cover plus the identity comparison.",
          "// Regenerate with python3 -B primitive_math.py.",
          "pub(super) const PRIME_PAIRS: &[(usize, usize)] = &["]
    rust.extend(f"    ({i}, {j})," for i,j in table)
    rust.append("];")
    (HERE/"primitive_math_pairs.rs").write_text("\n".join(rust)+"\n")
    report=dict(k=K,dense=len(GRID),ray_count=len(RAYS),shell_counts=by_length,promotion_full=L,
                promotion_reduced=reduced,primitive_degrees=multiples,without_promotion_outer=len(GRID)-((K//2+1)**2-1),
                constant_stride=dict(stride=65,upper=U,promotion=small,large_primes=len(large),edges=edges,
                                     matched=len(matching),unmatched=len(unmatched),simple_terms=len(simple),min_terms=len(optimal),compiled_terms=len(table)),
                finite=finite(),rescued=witness())
    (HERE/"primitive_math_check.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report["finite"]));print(report["constant_stride"])

if __name__=="__main__":main()
