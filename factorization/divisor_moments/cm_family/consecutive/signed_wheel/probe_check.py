"""Summarize the fixed dispatch panel; decode each valid saturation using ordinary affine group arithmetic."""
import csv
import gzip
from collections import defaultdict
from pathlib import Path

here=Path(__file__).resolve().parent
with gzip.open(here/"probe.tsv.gz","rt") as f:
    data=[{k:(v if k=="panel" else int(v)) for k,v in row.items()} for row in csv.DictReader(f,delimiter="\t")]
assert len(data)==864
lookup={(r["panel"],r["n"],r["mode"]):r for r in data}
assert len(lookup)==len(data)
fields=["stage2_calls","comparisons","saturations","old_proper","current_global",
        "oriented_proper","oriented_trivial","invalid_xz","skipped"]
print("panel   mode   "+"  ".join(fields))
for panel in ("primary","confirmation"):
    for mode in [0,1,2]:
        rows=[r for r in data if (r["panel"],r["mode"])==(panel,mode)]
        assert len(rows)==144
        print(panel,mode,*(sum(r[k] for r in rows) for k in fields))
print("Final divisors changed across dispatch variants:",sum(r["native_factor"]!=r["factor"] for r in data if r["mode"]==1))
for r in data:
    if r["current_global"]==0 or r["mode"]!=0: continue
    a,b,n=r["A"],r["b"],r["n"]
    new=lookup[r["panel"],n,1]
    skipped=lookup[r["panel"],n,2]
    if r["invalid_xz"]:
        print(f"N={n}, input Q has QZ={r['QZ']}; invalid-X:Z case stopped with baseline behavior")
        continue
    assert r["oriented_proper"]==1 and r["current_global"]==1
    factor=r["orientation_gcd"]
    print(f"N={n}, A={a}, b={b}, orientation gcd={factor}")
    for p in [factor,n//factor]:
        # Lift x(Q) to a known point with y=1 on a suitable Montgomery twist.
        # B*y^2=x^3+C*x^2+x has C=4*A24-2 for the native doubling formula.
        x=r["QX"]*pow(r["QZ"],-1,p)%p
        C=(4*r["A24n"]*pow(r["A24d"],-1,p)-2)%p
        B=(x**3+C*x*x+x)%p
        assert B%p!=0 and (C*C-4)%p!=0
        q=(x,1)
        def step(u):
            if u is None:return q
            s,t=u
            if s==x and (t+1)%p==0:return None
            slope=((3*s*s+2*C*s+1)*pow(2*B*t,-1,p) if s==x else (t-1)*pow(s-x,-1,p))%p
            out=(B*slope*slope-C-s-x)%p
            new_y=(slope*(s-out)-t)%p
            assert (out**3+C*out*out+out-B*new_y*new_y)%p==0
            return out,new_y
        chain=[None,q]
        while chain[-1] is not None and len(chain)<=a+b+2:chain.append(step(chain[-1]))
        h=len(chain)-1
        assert chain[-1] is None
        def xcoord(k):
            t=chain[k%h]
            return t[0] if t else None
        assert xcoord(a)==xcoord(b)
        assert (xcoord(a+1)==xcoord(b+1))==(p==factor)
        expected="difference" if (a-b)%h==0 else "sum"
        print(f"  p={p}, exact order {h}, {expected} side, ordinary x(Q)={x}")
    print(f"  stage-two sequences {r['stage2_calls']} -> {new['stage2_calls']}, comparisons {r['comparisons']} -> {new['comparisons']}; skip-only used {skipped['stage2_calls']} sequences / {skipped['comparisons']} comparisons")
