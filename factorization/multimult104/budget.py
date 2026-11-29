"""Certify the minimum sum of four native MPQS prefix lengths in painted positions."""
import argparse
from bisect import bisect_right
import csv
from itertools import zip_longest
from pathlib import Path
import sys

from frontier import add_weighted, encode, positions, read_trace, square_witness, thresholds


def archive(path):
    cases={}
    for line in path.open():
        tag=line[0]
        if tag=="I":
            hx=line.split()[4]
            family=[]
            cases[hx]=family
        elif tag=="P":
            length,disp,a,b,k,_,_,*fb=map(int,line.split()[1:])
            rows=[]
            family.append((length,disp,a,b,k,tuple(sorted(fb)),rows))
        elif tag=="K":
            index,r=map(int,line.split()[1:])
            rows.append((index,r))
    return cases


def add_poly(pivots, poly, birth=0):
    for row in poly.rows:
        add_weighted(pivots,row.vector,birth)


def minimum(families, lengths, limit, incumbent=None):
    """All splits up to limit. Equality with an already certified incumbent is dispensable."""
    best=limit+1
    answer=None
    if incumbent and sum(c[j] for c,j in zip(lengths,incumbent))<=limit:
        answer=tuple(incumbent)
        best=sum(c[j] for c,j in zip(lengths,answer))
    # Outer loops use the two families with fewest accessible polynomials.
    order=sorted(range(4),key=lambda i: bisect_right(lengths[i],best-1))
    fam=[families[i][:bisect_right(lengths[i],best-1)-1] for i in order]
    cost=[lengths[i][:len(f)+1] for i,f in zip(order,fam)]
    def grow(pivots, family, weighted):
        for i,poly in enumerate(family,1):
            add_poly(pivots,poly,i if weighted else 0)

    # base holds family 4 with weighted ordinal. In must3 and must4, respectively,
    # all rows of the other tail family are available for free.
    base={}
    grow(base,fam[3],True)
    must4=base.copy()
    grow(must4,fam[2],False)
    must3={}
    grow(must3,fam[3],False)
    grow(must3,fam[2],True)
    initial=(base,must3,must4)
    pairs=triples=0
    for i,ci in enumerate(cost[0]):
        if ci>=best: break
        if i:
            for pv in initial: add_poly(pv,fam[0][i-1])
        base2,need3,need4=[pv.copy() for pv in initial]
        for j,cj in enumerate(cost[1]):
            outer=ci+cj
            if outer>=best: break
            if j:
                for pv in (base2,need3,need4): add_poly(pv,fam[1][j-1])
            pairs+=1
            if 0 not in need3 or 0 not in need4: continue
            kmin,lmin=need3[0][1],need4[0][1]
            if outer+cost[2][kmin]+cost[3][lmin]>=best: continue
            sweep=base2.copy()
            for k,ck in enumerate(cost[2]):
                partial=outer+ck
                if partial+cost[3][lmin]>=best: break
                if k: add_poly(sweep,fam[2][k-1])
                if k<kmin: continue
                triples+=1
                if 0 not in sweep: continue
                l=sweep[0][1]
                candidate=partial+cost[3][l]
                if candidate<best:
                    witness=[0]*4
                    for rank,take in zip(order,(i,j,k,l)):
                        witness[rank]=take
                    best,answer=candidate,tuple(witness)
                if l==lmin: break
    return (best if answer is not None else None),answer,pairs,triples


def self_check():
    from itertools import chain, product
    from random import Random
    from frontier import Polynomial, Row, direct_productive, rows_of
    rng=Random(2489)
    def poly(cost,vectors):
        return Polynomial(cost,[Row(v,1,1,0) for v in vectors])
    # Three rows are insufficient in the first fixture. The second has four
    # equally cheap witnesses, the third no witness at any threshold.
    cases=[[[poly(w,[v])] for w,v in zip((2,3,2,3),vectors)]
           for vectors in ((2,6,12,9),(1,1,1,1),(2,4,6,8))]
    cases[1]=[[poly(2,[1])] for _ in range(4)]
    for _ in range(100):
        families=[]
        for _ in range(4):
            f=[]
            for _ in range(rng.randrange(2,5)):
                w=rng.randrange(1,4)
                f.append(poly(w,[rng.randrange(1,256) for _ in range(rng.randrange(4))]))
            families.append(f)
        cases.append(families)
    queries=0
    for families in cases:
        costs=list(map(positions,families))
        feasible=[]
        for take in product(*(range(len(f)+1) for f in families)):
            if direct_productive(chain.from_iterable(rows_of(f,k) for f,k in zip(families,take))):
                feasible.append((sum(c[k] for c,k in zip(costs,take)),take))
        seed=feasible[-1][1] if feasible else None
        for budget in (4,7,10,50):
            expected=min((v for v,_ in feasible if v<=budget),default=None)
            got,choice,_,_=minimum(families,costs,budget,seed)
            if got!=expected or (choice is not None and (got,choice) not in feasible):
                raise ValueError("weighted oracle disagreed with ordinary exhaustive search")
            queries+=1
    print(f"{queries} exact budget tests passed on {len(cases)} four-family fixtures")


if __name__=="__main__":
    if sys.argv[1:]==["--self-check"]:
        self_check()
        sys.exit()
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--exact",action="store_true")
    ap.add_argument("labels",type=Path)
    ap.add_argument("archive",type=Path)
    ap.add_argument("pair_frontier",type=Path)
    ap.add_argument("streams",type=Path,nargs=4)
    args=ap.parse_args()
    old=archive(args.archive)
    with args.labels.open() as f:
        labels={r["n_hex"]:(int(r["p_hex"],16),int(r["q_hex"],16)) for r in csv.DictReader(f,delimiter="\t")}
    with args.pair_frontier.open() as f:
        pairs={r["n_hex"]:r for r in csv.DictReader(f,delimiter="\t")}
    writer=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    writer.writerow(("seed id bits n_hex rank1_positions best_known_positions search_limit "
                     "minimum_positions prefix_lengths pass_10pct pass_20pct pass_50pct "
                     "outer_pairs tail_triples factor cofactor witness").split())
    for bundle in zip_longest(*(read_trace(path) for path in args.streams)):
        if None in bundle or len({r[0] for r in bundle})!=1: raise ValueError("unaligned case")
        key=bundle[0][0]
        hx=key[-1]
        raw=[r[1] for r in bundle]
        if old[hx][:len(raw[0])]!=raw[0]: raise ValueError("archived rank-1 trajectory mismatch")
        raw[0]=old[hx]
        n=int(hx,16)
        p,q=labels[hx]
        families=encode(n,p,q,raw)
        costs=[positions(f) for f in families]
        r1=next(thresholds([],families[0]))
        if r1 is None: raise ValueError("uncensored family lacks a K witness")
        rank1=costs[0][r1]
        baseline=(r1,0,0,0)
        pair=pairs[hx]
        if pair["lengths"]!="-" and int(pair["best_pair_positions"])<rank1:
            baseline=tuple(map(int,pair["lengths"].split(",")))
        bound=sum(c[i] for c,i in zip(costs,baseline))
        limit=bound if args.exact else rank1//2
        best,takes,no_outer,no_tail=minimum(families,costs,limit,baseline)
        if takes is None:
            factor=cofactor=support="-"
        else:
            factor,support=square_witness(n,families,takes)
            if factor not in (p,q): raise ValueError("mismatched square witness")
            factor,cofactor=min(factor,n//factor),max(factor,n//factor)
        outcomes=[int(best is not None and 100*best<=pct*rank1) for pct in (10,20,50)]
        writer.writerow([*key,rank1,bound,limit,best if best is not None else "-",
                         ",".join(map(str,takes)) if takes else "-",*outcomes,no_outer,no_tail,
                         factor,cofactor,support])
        sys.stdout.flush()
