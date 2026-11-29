"""Replay reuse of continued-fraction relations inside the native quadratic sieve matrix."""
import argparse
from collections import defaultdict
from math import gcd,isqrt,prod
from pathlib import Path
import sys

from bench_report import records
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"lp104"))
from graph import Kernel, Row, trace_cases, signature


BUDGETS = (0,64,256,1024,4096,16384)


def native_bases(trace):
    result = defaultdict(list)
    with trace.open() as f:
        for line in f:
            if line.startswith("I\t"):
                n = int(line.split()[1],16)
            elif line.startswith("F\t"):
                result[n].append(tuple(map(int,line.split()[1].split(","))))
    return result


def cf_rows(n, k, base, half):
    """Yield enough rows for every prefix; inputs include only N, the multiplier and native factor base."""
    d = k*n
    root = isqrt(d)
    q0 = 2 if half else 1
    m, q = (1 if half else 0), q0
    assert not half or d%4 == 1
    a = (root+m)//q
    old, x = 1, (a-(n+1)//2 if half else a) % n
    collected = []
    primorial = prod(base)
    for step in range(1,max(BUDGETS)+1):
        m = a*q-m
        assert (d-m*m)%q == 0
        q = (d-m*m)//q
        assert q>0 and q%q0 == 0
        residual = q//q0
        norm = -residual if step%2 else residual
        assert x*x%n == norm%n and gcd(x,n)==1
        covered = gcd(residual,primorial)
        while covered>1:
            residual //= covered
            covered = gcd(residual,covered)
        if residual < 1<<20:
            smooth = abs(norm)//residual
            factors = [(-1,1)] if norm<0 else []
            for p in base:
                if smooth%p == 0:
                    exp = 0
                    while smooth%p == 0:
                        smooth //= p
                        exp += 1
                    factors.append((p,exp))
                    if smooth==1:
                        break
            assert smooth==1
            if residual>1:
                factors.append((residual,1))
            collected.append((step,Row(0,0,x,norm,True,(),residual),factors))
        a = (root+m)//q
        old,x = x,(a*x+old)%n
    return collected


def bit_for(n,p,q):
    plog,qlog = signature(p),signature(q)
    def character(row, factors):
        assert gcd(row.y,n)==1
        pos = [(s,e) for s,e in factors if s!=-1]
        negative = row.value<0
        return plog(row.y,negative,pos) ^ qlog(row.y,negative,pos)
    return character


def earliest(n, stock, extras):
    state=Kernel()
    seen=set()
    # A repeated source with a distinct signed norm gives a separate valid relation.
    for label,rows in (("cf",extras),("sieve",stock)):
        for cf_index,(row,factors,character) in rows:
            key = (row.y%n,row.value)
            if key in seen:
                continue
            seen.add(key)
            d = state.insert(row,factors,character,n)
            if d:
                return row.poly,row.survivors,d,label,cf_index
    raise ValueError("native end state must provide a factor")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ("inputs","trace","reference"):
        ap.add_argument(k,type=Path)
    args=ap.parse_args()
    inputs={int(r["n_hex"],16):r for r in records(args.inputs)}
    reference={int(r["n_hex"],16):r for r in records(args.reference) if r["policy"]=="stock"}
    bases=native_bases(args.trace)
    assert set(inputs)==set(bases)==set(reference)
    print("seed","id","bits","n_hex","k","family","cf_steps","eligible_cf_rows",
          "native_polynomials","native_survivors","first_polynomial","first_survivors","factor_hex","source",
          "cf_steps_used",sep="\t")
    with args.trace.open() as src:
        for n,attempts in trace_cases(src):
            inp=inputs[n]
            p,q=(int(inp[key],16) for key in ("p_hex","q_hex"))
            assert p*q==n and p!=q
            char=bit_for(n,p,q)
            # On this pinned corpus each input completes in one native attempt.
            assert len(attempts)==len(bases[n])==1
            at=attempts[0]
            accepted=[r for r in at.rows if r.accepted]
            ks={(r.y*r.y-r.value)//n for r in accepted}
            assert len(ks)==1
            k,=ks
            assert k>0 and all(r.y*r.y-r.value==k*n for r in accepted)
            stock=[]
            for row in accepted:
                factors=row.base + (((row.rest,1),) if row.rest>1 else ())
                stock.append((0,(row,factors,char(row,factors))))
            for half in (False, True):
                prior=at.polynomials+1
                extras=[(step,(r,f,char(r,f))) for step,r,f in cf_rows(n,k,bases[n][0],half)]
                for limit in BUDGETS:
                    prefix=[(step,row) for step,row in extras if step<=limit]
                    poly,surv,d,source,cf_index=earliest(n,stock,prefix)
                    assert d in (p,q) and poly<=prior
                    if not limit:
                        assert poly==int(reference[n]["first_split_poly"])
                        assert surv==int(reference[n]["first_split_surv"])
                    prior=poly
                    print(inp["seed"],inp["id"],inp["bits"],inp["n_hex"],k,
                          "half" if half else "integer",limit,len(prefix),at.polynomials,
                          at.survivors,poly,surv,f"{d:x}",source,cf_index if source=="cf" else limit,sep="\t")


if __name__=="__main__":
    main()
