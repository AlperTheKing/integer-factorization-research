"""Reconstruct half-integral and integral norm runs from exact lattice vectors."""
import argparse
import csv
import subprocess
import sys
from collections import Counter
from math import isqrt, log
from pathlib import Path

sys.dont_write_bytecode = True
from oracle import Kernel, Row


SMALL = (3, 5, 7, 11, 13, 17, 19, 23, 29, 31)
CANDIDATES = tuple(k for k in range(1, 32, 2)
                   if all(k % (j*j) for j in range(2, isqrt(k)+1)))
PRIMES = tuple(p for p in range(2, 10000)
               if all(p % j for j in range(2, isqrt(p)+1)))


def multiplier(n):
    def score(k):
        terms = [-round(128*log(k))]
        for p in SMALL:
            z = n*k % p
            if not z:
                terms.append(round(256*log(p)/p))
            elif pow(z, (p-1)//2, p) == 1:
                terms.append(round(512*log(p)/(p-1)))
        return sum(terms)
    return max((k for k in CANDIDATES if k*n%8 == 1), key=score)


def norm(a, b, h, constant):
    # N(a-b*w), w a root of X^2-h*X+constant.
    return a*a - h*a*b + constant*b*b


def polynomials(n, d, den, radius, length, ordinary):
    s = isqrt(d)
    h = den-1
    constant = (h*h-d)//(den*den)
    image = ((n+1)//2) if den == 2 else 0
    period_p, period_q = h, den
    prev_p, prev_q, curr_p, curr_q = 0, 1, 1, 0
    if ordinary:
        u = (s+h)//den
        for j in range(length):
            a, b, c = 1, 2*u-h, norm(u,1,h,constant)
            left = (j//2 if j%2 == 0 else -(j//2+1))*(2*radius+1)
            yield a,b,c,1,(u-image)%n,left
        return
    for _ in range(length):
        dist, selected = None, None
        for _ in range(radius):
            digit = (s+period_p)//period_q
            prev_p, curr_p = curr_p, digit*curr_p+prev_p
            prev_q, curr_q = curr_q, digit*curr_q+prev_q
            period_p = digit*period_q-period_p
            period_q, rem = divmod(d-period_p**2,period_q)
            if rem: raise ValueError("inexact complete-quotient recurrence")
            error = abs(period_q*radius-isqrt(2*d))
            if dist is None or error < dist:
                selected = curr_p,curr_q,prev_p,prev_q
                dist = error
        u, v, r, t = selected
        a = norm(u,v,h,constant)
        c = norm(r,t,h,constant)
        b = norm(u+r,v+t,h,constant)-a-c
        if b*b-4*a*c != 4*d//(den*den) or abs(u*t-r*v) != 1:
            raise ValueError("invalid norm lattice")
        num, div = -b, 2*a
        if div < 0: num,div = -num,-div
        left = (2*num+div)//(2*div)-radius
        yield a,b,c,(u-image*v)%n,(r-image*t)%n,left


def audit_one(n, radius, length, family, observed, result, counts):
    k = 1 if family < 3 else multiplier(n)
    d = k*n
    den = 2 if family in (5,6) or family == 2 and d%4 == 1 else 1
    base = [p for p in PRIMES if p == 2 or pow(d%p,(p-1)//2,p) in (0,1)][:73]
    if len(base)!=73 or result[3] != base[-1]: raise ValueError("factor base disagreement")
    kernel = Kernel(n)
    seen = set()
    index = 0
    for poly, (a,b,c,x,y,left) in enumerate(
            polynomials(n,d,den,radius,length,family in (0,3,6)),1):
        for p in base:
            if p==2:
                counts['two_roots_'+str(sum((a*z*z+b*z+c)%2==0 for z in (0,1)))]+=1
            elif d%p==0:
                counts['ramified_constant' if a%p==b%p==0 else 'ramified_quadratic']+=1
            elif a%p==0:
                counts['split_linear']+=1
        for t in range(left,left+2*radius+1):
            val=(a*t+b)*t+c
            root=(x*t+y)%n
            if (root*root-val)%n or not val: raise ValueError("incorrect norm projection")
            counts["values"]+=1
            rest=abs(val)
            parities=[-1] if val<0 else []
            for p in base:
                parity=0
                while rest%p==0:
                    rest//=p
                    parity^=1
                if parity: parities.append(p)
            if rest>=128*base[-1]: continue
            counts["accepted"]+=1
            if index >= len(observed) or observed[index] != (root,val,rest):
                raise ValueError(("row mismatch",n,family,poly,t,index))
            index+=1
            hit=None
            if root not in seen:
                seen.add(root)
                hit=kernel.insert(Row(0,index,root,val,rest,tuple(parities)),
                                  (rest,) if rest>1 else ())
            if hit:
                factor=result[4]
                if index!=len(observed) or factor not in (hit[0],n//hit[0]) or poly!=result[2]:
                    raise ValueError("first factor-producing relation disagrees")
                counts["positive"]+=1
                return
    if index!=len(observed) or result[4] or result[2]!=length:
        raise ValueError("exhausted stream disagrees")
    counts["negative"]+=1


def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("manifest",type=Path); arg.add_argument("trace",type=Path)
    arg.add_argument("--timings",type=Path,help="replay every reported positive on the certified panel")
    args=arg.parse_args()
    with args.manifest.open() as f: records=list(csv.DictReader(f,delimiter="\t"))
    buckets={}
    for rec in records:
        n=int(rec["n_hex"],16)
        if n!=int(rec["p_hex"],16)*int(rec["q_hex"],16): raise ValueError("bad manifest")
        buckets.setdefault(multiplier(n),n)
    inputs=sorted(set(buckets.values())|{int(records[i]["n_hex"],16) for i in (0,32,65,66)})
    cases=[(n,64,4,m) for n in inputs for m in range(7)]
    # Two registered-size cases exercise early stopping and longer big-integer bases.
    cases.extend((inputs[0],256,64,m) for m in (0,5))
    witnesses={}
    if args.timings:
        with args.timings.open() as f:
            timed=csv.DictReader((s for s in f if not s.startswith("#")),delimiter="\t")
            for row in timed:
                d=int(row["divisor_hex"],16)
                if not d: continue
                case=(int(row["n_hex"],16),int(row["bound"]),int(row["limit"]),int(row["mode"]))
                if case in witnesses: raise ValueError("duplicate native witness")
                witnesses[case]=d
        seen=set(cases)
        cases.extend(key for key in witnesses if key not in seen)
    data="".join(f"{n:x} {r} {c} {f}\n" for n,r,c,f in cases)
    run=subprocess.run([args.trace.resolve()],input=data,text=True,capture_output=True,check=True)
    lines=iter(run.stdout.splitlines())
    counters=Counter()
    for case in cases:
        n,r,c,f=case
        if next(lines)!=f"I {n:x} {r} {c} {f}": raise ValueError("missing case")
        observed=[]
        for line in lines:
            if line.startswith("E "): break
            observed.append(tuple(int(v,16) for v in line.split()))
        _,full,partial,polys,last,factor=line.split()
        result=(int(full),int(partial),int(polys),int(last),int(factor,16))
        if int(full)+int(partial)!=len(observed): raise ValueError("bad total")
        if case in witnesses and result[4]!=witnesses[case]:
            raise ValueError("instrumented and timed proper divisors disagree")
        audit_one(*case,observed,result,counters)
    if next(lines,None) is not None: raise ValueError("unexpected trailing output")
    print("# Exact quadratic-order norms, integer convergents, direct trial valuations, signed square dependencies")
    print("fixture_inputs",len(inputs),"total_distinct_inputs",len({k[0] for k in cases}),
          "families",7,"cases",len(cases),"scored_multipliers",
          ",".join(map(str,sorted(buckets))),sep="\t")
    print("native_positive_witnesses",len(witnesses),sep="\t")
    for label,num in sorted(counters.items()): print(label,num,sep="\t")

if __name__=="__main__": main()
