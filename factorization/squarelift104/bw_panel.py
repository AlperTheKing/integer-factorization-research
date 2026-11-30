"""Reconstruct stock GF(2) dependencies and check matched Rust extraction."""
import argparse
import csv
from hashlib import sha256
from math import gcd, isqrt, prod
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent/"lp104"))
from graph import trace_cases

FROZEN_HASH = "101884a2a2b2bb9f2014144e59b41a9d54d07464366b786d06ae994d2f5a6f93"
SMALL_BASE = [2,3,5,7,11,13,17,19]


def dependencies(rows):
    basis, columns, coords = {}, {}, []
    for x, y, value, factors, poly, survivors in rows:
        bits = 0
        for prime, e in factors:
            if e % 2:
                bits |= 1 << columns.setdefault(prime, len(columns))
        provenance = 1 << len(coords)
        coords.append((x,y))
        while bits:
            t = bits.bit_length()-1
            if t not in basis:
                basis[t] = bits, provenance
                break
            b, p = basis[t]
            bits ^= b
            provenance ^= p
        if not bits:
            points = []
            while provenance:
                v = provenance & -provenance
                points.append(coords[v.bit_length()-1])
                provenance -= v
            yield poly, survivors, points


def micro_cases():
    primes = [p for p in range(3,85,2) if all(p%d for d in range(2,isqrt(p)+1))]
    for n in sorted({p*q for p in primes for q in primes if p<q and p*q<=255}):
        rows = []
        for y in range(1,7):
            for u in range(-12,13):
                x = isqrt(n)*y + u
                v = x*x-n*y*y
                if x<=0 or gcd(x,y)!=1 or gcd(x,n)!=1 or abs(v)<=1:
                    continue
                rest, factors = abs(v), [(-1,1)] if v<0 else []
                for p in SMALL_BASE:
                    e = 0
                    while rest%p==0:
                        rest//=p
                        e+=1
                    if e:
                        factors.append((p,e))
                if rest==1:
                    rows.append((x,y,v,factors,y,len(rows)+1))
        yield n, dependencies(rows)


def streamed_cases(path):
    assert sha256(path.read_bytes()).hexdigest()==FROZEN_HASH
    with path.open() as f:
        for n, attempts in trace_cases(f):
            multipliers = {(r.y*r.y-r.value)//n for a in attempts for r in a.rows}
            if multipliers != {1}:
                continue
            polys = survs = 0
            deps = []
            for a in attempts:
                rows,seen = [],set()
                for r in a.rows:
                    if not r.accepted or r.y in seen:
                        continue
                    seen.add(r.y)
                    assert r.y*r.y-r.value==n
                    factors = r.base + ((('r',r.rest),1),) if r.rest>1 else r.base
                    rows.append((r.y,1,r.value,factors,polys+r.poly,survs+r.survivors))
                deps.extend(dependencies(rows))
                polys+=a.polynomials
                survs+=a.survivors
            yield n, deps


def exact_qs(n, pts):
    v=prod(x*x-n*y*y for x,y in pts)
    h=isqrt(v)
    assert h*h==v
    x=prod(x for x,_ in pts)%n
    return min((d for d in (gcd(x-h,n),gcd(x+h,n)) if 1<d<n),default=0)


def crosscheck(n, pts):
    """Use full unbounded products and an explicit SL2 completion, independent of the Rust root residue."""
    a, b = 1, 0
    for x,y in pts:
        a,b=a*x+n*b*y,a*y+b*x
    tr=int(n%4==1)
    t=(1-n)//4 if tr else -n
    if tr:
        a,b=a-b,2*b
    g=gcd(a,b)
    a,b=a//g,b//g
    z2=a*a+tr*a*b+t*b*b
    z=isqrt(z2)
    assert z*z==z2
    w=pow(a,-1,abs(b)) if b else a
    h=(a*w-1)//b if b else 0
    assert a*w-b*h==1
    cross=2*a*h+tr*(a*w+b*h)+2*t*b*w
    delta=tr*tr-4*t
    root=isqrt(delta)
    ceiling=max(z,root)
    mid=ceiling-(ceiling+cross)%(2*z)
    end=(mid*mid-delta)//(4*z)
    assert mid*mid-4*z*end==delta
    reduced=lambda mid,end: 0<mid<=root and root<mid+2*abs(end) and 2*abs(end)<=root+mid
    def step(mid,end):
        ceiling=max(abs(end),root)
        nxt=ceiling-(ceiling+mid)%(2*abs(end))
        den,rem=divmod(nxt*nxt-delta,4*end)
        assert rem==0
        return nxt,den
    reduce=0
    while not reduced(mid,end):
        if reduce==65536:
            return 0,reduce,0,0,0
        mid,end=step(mid,end)
        reduce+=1
    for walk in range(1,65537):
        nxt,den=step(mid,end)
        if mid==nxt:
            d=gcd(n,abs(end))
            endpoint=min(d,n//d) if 1<d<n else 0
            m=gcd(n,mid//2 if mid%2==0 else mid)
            return max(endpoint,min(m,n//m) if 1<m<n else 0),reduce,walk,1,endpoint
        mid,end=nxt,den
    return 0,reduce,65536,0,0


def running(exe, cases, public):
    payload, meta = [],[]
    for n, ds in cases:
        qs_seen=False
        for idx,(poly,at,pts) in enumerate(ds,1):
            q=exact_qs(n,pts)
            tag=f"{n}-{idx}"
            payload.append(" ".join([tag,str(n)]+[f"{x}:{y}" for x,y in pts]))
            meta.append((n,idx,poly,at,pts,q))
            qs_seen |= bool(q)
            if idx>=4 and (qs_seen or not public):
                break
    result=subprocess.run([str(exe.resolve())],input="\n".join(payload)+"\n",text=True,capture_output=True,check=True)
    expected={}
    if public:
        with (HERE.parent/"results/lp104-graph.tsv").open() as f:
            expected={int(r['n_hex'],16):(int(r['first_dep_poly']),int(r['first_split_poly']),int(r['first_split_surv']))
                      for r in csv.DictReader(f,delimiter='\t') if r['policy']=='stock'}
    totals={}
    out=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    out.writerow('n dep poly survivors rows qs bw reductions walk completed endpoint'.split())
    for rec,params in zip(csv.DictReader(result.stdout.splitlines(),delimiter='\t'),meta,strict=True):
        n,i,poly,at,pts,qs=params
        assert (int(rec['n']),int(rec['rows']),int(rec['qs']))==(n,len(pts),qs)
        expected_bw=crosscheck(n,pts)
        assert expected_bw==tuple(int(rec[k]) for k in ('bw','reductions','walk','completed','endpoint'))
        if n not in totals:
            totals[n]=[poly,0,0]
        if not totals[n][1] and qs:
            totals[n][1:]=[poly,at]
        out.writerow([n,i,poly,at,len(pts),qs,*expected_bw])
    if public:
        assert len(totals)==58
        assert all(tuple(v)==expected[n] for n,v in totals.items())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('--trace',type=Path)
    args=parser.parse_args()
    running(args.executable,streamed_cases(args.trace) if args.trace else micro_cases(),bool(args.trace))
