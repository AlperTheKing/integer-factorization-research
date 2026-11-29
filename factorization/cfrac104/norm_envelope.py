"""Exact signed-square reach of finite coefficient-selected and contiguous norm intervals."""
import argparse
from collections import deque
import csv
from math import gcd, isqrt, prod
from pathlib import Path
from statistics import median

from oracle import certified_residuals

# Selected before inspecting the per-input results: one product at each fourth width.
SEED = 104801
IDS = tuple(range(0, 33, 4))
SCHEDULE = ((64, (16,)), (256, (16, 64)))


def records(path):
    with path.open() as f:
        return list(csv.DictReader((s for s in f if not s.startswith("#")), delimiter="\t"))


def polynomials(n, radius, count, family):
    s = isqrt(n)
    target = isqrt(2*n)
    mid, q, old, x, y, sign = s, n-s*s, 1, s, 1, 1
    for j in range(count):
        if family == 0:
            left = (j//2 if j%2 == 0 else -(j//2+1))*(2*radius+1)
            yield (1,s,s*s-n,1,s,left)
        else:
            best = None
            distance = None
            for _ in range(radius):
                test = abs(radius*q-target)
                if distance is None or test < distance:
                    distance = test
                    best = (-sign*q,sign*mid,sign*old,x,y,(2*mid+q)//(2*q)-radius)
                partial = (s+mid)//q
                mid = partial*q-mid
                nxt, remainder = divmod(n-mid*mid,q)
                if remainder or nxt <= 0:
                    raise ArithmeticError("bad complete quotient")
                q,old,x,y,sign = nxt,q,(partial*x+y)%n,x,-sign
            yield best


def generate(n, radius, count, family):
    output = []
    for a,b,c,u,v,left in polynomials(n,radius,count,family):
        if b*b-a*c!=n or any(w%n for w in (u*u-a,u*v-b,v*v-c)):
            raise ArithmeticError("quadratic norm invariant")
        for i in range(left,left+2*radius+1):
            y = (u*i+v)%n
            value = a*i*i+2*b*i+c
            if not value or (y*y-value)%n or gcd(y,n)!=1:
                raise ArithmeticError("incorrect or nonunit square-congruence row")
            output.append((y,value))
    return output


def baseprimes(n):
    p = 3
    base = [2]
    while len(base)<73:
        if all(p%d for d in range(2,isqrt(p)+1)) and pow(n,(p-1)//2,p)==1:
            base.append(p)
        p += 2
    return set(base)


def exact_kernel(n, values, parity, eligible):
    # Singleton peeling preserves every dependency and its original insertion time.
    incidence = {}
    for i in eligible:
        for p in parity[i]:
            count,which = incidence.get(p,(0,0))
            incidence[p] = count+1,which^i
    live = set(eligible)
    work = deque(p for p,(c,_) in incidence.items() if c==1)
    while work:
        p = work.popleft()
        c,i = incidence[p]
        if c!=1:
            continue
        live.remove(i)
        for q in parity[i]:
            z,j=incidence[q]
            incidence[q]=z-1,j^i
            if z==2:
                work.append(q)
    # Rows removed by peeling can contribute no square products, including at earlier prefixes.
    cols, basis, sources = {},{},[]
    first, divisor, witness, nullity = 0,0,(),0
    for row in sorted(live):
        mask=0
        for p in parity[row]:
            mask |= 1<<cols.setdefault(p,len(cols))
        provenance = 1<<len(sources) if not first else 0
        sources.append(row)
        while mask:
            j=mask.bit_length()-1
            if j not in basis:
                basis[j]=mask,provenance
                break
            m,why=basis[j]
            mask ^= m
            if not first:
                provenance ^= why
        else:
            nullity+=1
            if first:
                continue
            chosen=[]
            while provenance:
                bit=provenance & -provenance
                chosen.append(sources[bit.bit_length()-1])
                provenance ^= bit
            product=prod(values[j][1] for j in chosen)
            if product<=0:
                raise ArithmeticError("negative signed-square dependency")
            y=isqrt(product)
            x=1
            for j in chosen:
                x=x*values[j][0]%n
            if y*y!=product or (x*x-y*y)%n:
                raise ArithmeticError("false integer-square dependency")
            divisors=[gcd(x-y,n),gcd(x+y,n)]
            if 1<min(divisors):
                if prod(divisors)!=n:
                    raise ArithmeticError("noncomplementary gcds")
                first,divisor,witness=row+1,min(divisors),tuple(j+1 for j in chosen)
    if nullity!=len(live)-len(basis):
        raise ArithmeticError("rank mismatch")
    return len(live),nullity,first,divisor,witness


def audit(args):
    task=[r for r in records(args.manifest) if int(r["seed"])==SEED and int(r["id"]) in IDS][:args.limit]
    bench={(r["n_hex"],int(r["bound"]),int(r["limit"]),int(r["mode"])):r
           for r in records(args.benchmark) if int(r["method"])==0 or int(r["bound"])}
    print("seed\tid\tn_hex\tbits\tR\tpolys\tfamily\tpolicy\tpositions\tretained\tcore\tnullity\tfirst_position\tfirst_poly\tdivisor_hex\tcontrol_us\twitness")
    for rec in task:
        hx=rec["n_hex"]
        n,p,q=(int(rec[k],16) for k in ("n_hex","p_hex","q_hex"))
        assert p*q==n and p<q and int(rec["bits"])==72+int(rec["id"])
        base=baseprimes(n)
        base_limit=128*max(base)
        wall=median(map(int,bench[hx,0,0,0]["wall_ns"].split(",")))/1000
        for radius,counts in SCHEDULE:
            for family in (0,2):
                values=generate(n,radius,max(counts),family)
                fact=certified_residuals((abs(v) for _,v in values),args.factor_helper)
                columns=[]
                keep=[]
                for i,(_,v) in enumerate(values):
                    ff=fact[abs(v)]
                    outside=prod(p**e for p,e in ff if p not in base)
                    if outside<base_limit:
                        keep.append(i)
                    columns.append(((-1,) if v<0 else ())+tuple(p for p,e in ff if e%2))
                for count in counts:
                    size=count*(2*radius+1)
                    native=bench[hx,radius,count,family]
                    if max(base)!=int(native['k1']):
                        raise ValueError("factor base differs from native")
                    for name,ids in (("native-filter",[i for i in keep if i<size]),("all-factored",range(size))):
                        core,nullity,t,d,wit=exact_kernel(n,values,columns,ids)
                        poly=(t+2*radius)//(2*radius+1)
                        if d and d not in (p,q):
                            raise ValueError("unexpected prime divisor")
                        if name=="native-filter":
                            nd=int(native["divisor_hex"],16)
                            if bool(d)!=bool(nd) or d and poly!=int(native["k0"]):
                                raise ValueError("native-filter first successful polynomial disagrees")
                            if not d and len(ids)!=int(native["smooth"])+int(native["partials"]):
                                raise ValueError("native-filter retained count disagrees")
                        print(SEED,rec["id"],hx,rec["bits"],radius,count,family,name,size,len(ids),
                              core,nullity,t,poly,f"{d:x}",f"{wall:.4f}",",".join(map(str,wit)) or "-",sep="\t",flush=True)


def summarize(path):
    rows=records(path)
    keys=("R","polys","family","policy")
    print("R\tpolys\tfamily\tpolicy\tinputs\tpositions\tretained\tcore\tnullity\tsplit_widths\tbaseline_us\tfree_hits_us\tbaseline_over_free")
    for key in sorted({tuple(r[c] for c in keys) for r in rows}):
        group=[r for r in rows if tuple(r[c] for c in keys)==key]
        if sorted(int(r["id"]) for r in group)!=list(IDS) or len({r["seed"] for r in group})!=1:
            raise ValueError("incomplete finite panel")
        hits=[r for r in group if int(r["first_position"])]
        total=sum(float(r["control_us"]) for r in group)/len(group)
        left=sum(float(r["control_us"]) for r in group if not int(r["first_position"]))/len(group)
        fields=[sum(int(r[c]) for r in group) for c in ("positions","retained","core","nullity")]
        print(*key,len(group),*fields,",".join(r["bits"] for r in hits) or "-",
              f"{total:.3f}",f"{left:.3f}",f"{total/left:.4f}",sep="\t")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="command",required=True)
    run=sub.add_parser("audit")
    for arg in ("manifest","benchmark","factor_helper"):
        run.add_argument(arg,type=Path)
    run.add_argument("--limit",type=int,default=9)
    sub.add_parser("summary").add_argument("observations",type=Path)
    args=ap.parse_args()
    if args.command=="audit":
        audit(args)
    else:
        summarize(args.observations)


if __name__=="__main__":
    main()
