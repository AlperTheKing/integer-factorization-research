"""Check the held-out polynomial timings against certified local multiplicative orders."""
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from math import gcd, isqrt
from pathlib import Path
from statistics import mean, median

from reach import check_certificate, make_certificate, pairs, records


def events(p, q, pair_order, orders):
    n, cap = p*q, 65536
    found = {}
    for a, b in pair_order:
        start = isqrt(4*a*b*n-1)+1
        ep, eq = a*q+b*p-start, a*p+b*q-start
        pp = set(range(ep % orders[p], cap, orders[p]))
        qq = set(range(eq % orders[q], cap, orders[q]))
        hits = {j: {p} for j in pp-qq}
        hits.update({j: {q} for j in qq-pp})
        for j in pp & qq:
            z = start+j
            disc = z*z-4*a*b*n
            y = isqrt(disc)
            if y*y == disc and (z-y) % 2 == 0:
                factors = {gcd(n,(z-y)//2),gcd(n,(z+y)//2)} & {p,q}
                if factors:
                    hits[j] = factors
        if hits:
            found[a,b] = hits
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest", type=Path)
    ap.add_argument("timings", type=Path)
    ap.add_argument("certificate", type=Path)
    ap.add_argument("--create-with-gp")
    args = ap.parse_args()
    inputs = {int(r["n_hex"],16): (int(r["p_hex"],16),int(r["q_hex"],16),r["panel"])
              for r in records(args.manifest)}
    assert len(inputs) == 198 and all(p*q==n and p<q for n,(p,q,_) in inputs.items())
    if args.create_with_gp:
        with args.certificate.open("w") as out, redirect_stdout(out):
            make_certificate({t for p,q,_ in inputs.values() for t in (p,q)},args.create_with_gp)
    orders = check_certificate(args.certificate)
    pair_order = pairs(8)
    hits = {n: events(p,q,pair_order,orders) for n,(p,q,_) in inputs.items()}
    panels = defaultdict(list)
    counted = Counter()
    induced = Counter()
    offsets = []
    for row in records(args.timings):
        n = int(row["n_hex"],16)
        p,q,panel = inputs[n]
        name = row["method"]
        if not name.startswith(("separate-","collective-","scalar-")):
            continue
        cap = int(name.split("-")[1])
        assert cap in (16384,65536)
        d = int(row["divisor_hex"],16)
        eligible = {pair: {j: fs for j,fs in h.items() if j<cap} for pair,h in hits[n].items()}
        eligible = {pair: h for pair,h in eligible.items() if h}
        assert bool(d) == bool(eligible)
        if d:
            assert d in (p,q) and any(d in fs for h in eligible.values() for fs in h.values())
        if name == "separate-65536" and panel != "ordinary":
            j = 4*q+p-isqrt(16*n-1)-1-7*(p-1)//2
            character = p % 8 in (1,7)
            assert character == (pow(2,(p-1)//2,p)==1)
            assert 0<=j<cap and (p in hits[n].get((4,1),{}).get(j,set())) == character
            label = int(row["hit_a"]),int(row["hit_b"])
            assert label == ((4,1) if character else (8,7))
            induced[panel,character]+=1; offsets.append(j)
        if name.startswith("collective-"):
            baby=1
            while 4*baby*baby<=43*cap:
                baby*=2
            degree=43*(cap//baby)
            assert int(row["pairs"])==43 and int(row["terms"])==43*cap
            assert int(row["scratch_bytes"])==16*(degree+1)+64*(2*degree+baby+1)
            conv=1
            width=16
            while width<degree:
                conv+=len(range(0,degree-width,2*width))
                width*=2
            assert int(row["convolutions"])==conv
        ident=(n,name)
        counted[ident]+=1
        samples=list(map(int,row["wall_ns"].split(",")))
        assert len(samples)==4 and min(samples)>0
        panels[panel,name].append((bool(d),median(samples)/1000))
    assert len(counted)==198*5 and max(counted.values())==1
    print("panel","method","inputs","hits","mean_of_wall_medians_us",sep="\t")
    for (panel,name),rows in sorted(panels.items()):
        print(panel,name,len(rows),sum(h for h,_ in rows),f"{mean(t for _,t in rows):.3f}",sep="\t")
    print("# early (4,1) at half-order shift among constructed cases",
          induced["short87",True],induced["long87",True],len(offsets),min(offsets),max(offsets),sep="\t")


if __name__=="__main__":
    main()
