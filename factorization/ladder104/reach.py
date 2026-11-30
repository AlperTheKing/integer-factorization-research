"""Replay all signed collisions between published stage-one ladder registers."""
import argparse
import csv
from collections import defaultdict
from fractions import Fraction
from math import gcd, isqrt, lcm
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "twist104"))
from coverage import add, dbl, direct
from suyama_pool import combine, read
from suyama_local import setup
from local_orders import scalar


def indices(m):
    # Both x-only registers are produced by each bit of the binary ladder.
    result = [0, 1, 2]
    k = 1
    for bit in bin(m)[3:]:
        k = 2*k + int(bit)
        result.extend((k, k+1))
    return list(dict.fromkeys(result))


def distinguishing_pair(A, op, oq):
    reps = ({}, {})
    for i in A:
        rep = []
        for seen, order in zip(reps, (op, oq), strict=True):
            r = i % order
            rep.append(seen.setdefault(min(r, (-r) % order), i))
        if rep[0] != rep[1]:
            j = rep[0] if rep[0] != i else rep[1]
            left = (i-j) % op == 0 or (i+j) % op == 0
            right = (i-j) % oq == 0 or (i+j) % oq == 0
            assert left != right
            return (j, i), left
    return None, None


def coordinates(n, curve, x, m):
    a24 = (curve+2)*pow(4,-1,n) % n
    point = (x, 1)
    lo, hi = point, dbl(point, a24, n)
    result = {0: (1,0), 1: lo, 2: hi}
    k = 1
    for bit in bin(m)[3:]:
        odd = add(lo, hi, point, n)
        if bit == "0":
            lo, hi = dbl(lo, a24, n), odd
        else:
            lo, hi = odd, dbl(hi, a24, n)
        k = 2*k + int(bit)
        result[k], result[k+1] = lo, hi
    return result


def verify_partitions(A, points, prime, order):
    # One field inversion and linear multiplication over all finite endpoints.
    product = 1
    prefixes = {}
    for i in A:
        x,z = points[i]
        if z % prime == 0:
            assert x % prime != 0
        else:
            prefixes[i] = product
            product = product * z % prime
    inv = pow(product, -1, prime)
    values = {}
    for i,pre in reversed(prefixes.items()):
        x,z = points[i]
        values[i] = x * pre * inv % prime
        inv = inv * z % prime
    assert inv == 1
    affine_reps, order_reps = {}, {}
    for i in A:
        r = i % order
        left = affine_reps.setdefault(values.get(i), i)
        right = order_reps.setdefault(min(r,(-r)%order), i)
        assert left == right


def inspect(rows, m, A, verify):
    assert all(r["status"] == "ok" and r["sigma_used"] == rows[0]["sigma_used"] for r in rows)
    n = int(rows[0]["n_hex"],16)
    p,q = [int(r["prime"]) for r in rows]
    assert p*q == n
    curve = combine(rows, "A_mod_p", p, q)
    x = combine(rows, "x_mod_p", p, q)
    stage, baseline = direct(n, curve, Fraction(x), m)
    assert baseline in (0,p,q)
    orders = [int(r["order"]) for r in rows]
    pair, first = distinguishing_pair(A, *orders)
    if pair or verify:
        points = coordinates(n, curve, x, m)
        assert all(gcd(n, xx, z) == 1 for xx,z in points.values())
        if verify:
            for prime, order in zip((p,q),orders,strict=True):
                verify_partitions(A, points, prime, order)
    if pair is None:
        return stage, baseline, 0, 0, 0, 0
    j,i = pair
    a,b = points[i]
    c,d = points[j]
    cross = (a*d-c*b) % n
    factor = gcd(cross, n)
    assert factor == (p if first else q)
    return stage, baseline, factor, j, i, cross


def toy_witness():
    p,q = 20149,20089
    n = p*q
    curve, x, twist = setup(Fraction(6))
    def reduce(t, modulus):
        return t.numerator * pow(t.denominator, -1, modulus) % modulus
    for r,order in ((p,3338),(q,5007)):
        assert all(r % d for d in range(2,isqrt(r)+1))
        a,xx,b = [reduce(t,r) for t in (curve,x,twist)]
        card = r+1
        for h in range(r):
            rhs = (h**3+a*b*h*h+b*b*h) % r
            legendre = pow(rhs,(r-1)//2,r)
            card += -1 if legendre == r-1 else legendre
        assert card == 20028
        a24 = (a+2)*pow(4,-1,r) % r
        assert scalar(xx,order,r,a24)[1] == 0
        for ell in (2 if r == p else 3,1669):
            assert all(ell % d for d in range(2,isqrt(ell)+1))
            assert scalar(xx,order//ell,r,a24)[1] != 0
    m = lcm(*range(1,65))
    assert 3338//gcd(3338,m) == 5007//gcd(5007,m) == 1669
    a,xx = reduce(curve,n), reduce(x,n)
    assert direct(n,a,Fraction(xx),m) == ("miss",0)
    pts = coordinates(n,a,xx,m)
    assert all(gcd(n,h,z) == 1 for h,z in pts.values())
    verify_partitions(indices(m),pts,p,3338)
    verify_partitions(indices(m),pts,q,5007)
    assert distinguishing_pair(indices(m),3338,5007) == ((2,125177),False)
    (h,z), (y,v) = pts[2], pts[125177]
    cross = (h*v - y*z) % n
    assert gcd(n,cross) == q
    print(f"N={n} P2=({h}:{z}) P125177=({y}:{v}) cross={cross} gcd={q}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cases", action="store_true")
    ap.add_argument("--validate", action="store_true", help="compare every local affine and signed-order partition")
    ap.add_argument("--witness", action="store_true", help="verify a separate constructed 29-bit collision")
    args = ap.parse_args()
    if args.witness:
        toy_witness()
        return
    curves = defaultdict(list)
    for row in read("suyama_orders.tsv"):
        curves[row["n_hex"],row["A"]].append(row)
    assert len(curves) == 594 and all(len(rows) == 2 for rows in curves.values())
    costs = {r["n_hex"]:Fraction(r["classic_wall_ns"]) for r in read("coverage_policies.tsv")
             if r["policy"]=="base2" and r["B1"]=="64"}
    output = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    if args.cases:
        output.writerow("B n_hex curve stage classical_factor monitor_factor i j cross_residue".split())
    else:
        output.writerow("B indices pairs raw_XZ_bytes scope inputs attempts stage_attempts ladder_attempts combined_attempts stage_inputs ladder_inputs union_inputs extra_inputs union_free_speed".split())
    for bound in (64,128,256,512):
        m = lcm(*range(1,bound+1))
        A = indices(m)
        data = []
        for (n_hex, curve), rows in curves.items():
            stage, base, hit, i, j, cross = inspect(rows, m, A, args.validate)
            data.append((n_hex,curve,base,hit))
            if args.cases:
                output.writerow((bound,n_hex,curve,stage,base,hit,i,j,cross))
        if args.cases:
            continue
        for scope in ("first", "nine"):
            selected = [r for r in data if scope == "nine" or r[1] == "s6"]
            base = {n for n,c,b,h in selected if b}
            hits = {n for n,c,b,h in selected if h}
            union = base | hits
            miss_cost = sum(v for n,v in costs.items() if n not in union)
            output.writerow((bound,len(A),len(A)*(len(A)-1)//2,32*len(A),
                             scope,len(costs),len(selected),sum(bool(b) for n,c,b,h in selected),
                             sum(bool(h) for n,c,b,h in selected),
                             sum(bool(b or h) for n,c,b,h in selected),len(base),len(hits),
                             len(union),len(hits-base),f"{float(sum(costs.values())/miss_cost):.6f}"))


if __name__ == "__main__":
    main()
