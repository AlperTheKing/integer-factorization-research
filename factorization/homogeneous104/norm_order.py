"""Rank homogeneous QS sites by absolute norm and replay the first useful square."""
import argparse
import csv
from math import isqrt
from pathlib import Path

from replay import cases, multi, prepare


def norm_intervals(a, b, d, v, bands, bound):
    """Integer u in bands satisfying |(Au+Bv)^2-Dv^2| <= A*bound."""
    if bound < 0:
        return
    radicand = d * v * v
    lower_square = max(0, radicand - a * bound)
    low = 1 + isqrt(lower_square - 1) if lower_square else 0
    high = isqrt(radicand + a * bound)
    signs = [(-high, high)] if low == 0 else [(-high, -low), (low, high)]
    for start, width in bands:
        for lower, upper in signs:
            left = max(start, -((b*v - lower) // a))
            right = min(start + width - 1, (upper - b*v) // a)
            if left <= right:
                yield left, right


def cutoff_count(n, groups, bound):
    return sum(right - left + 1 for group in groups
               for left, right in norm_intervals(group.a, group.b, group.k*n, group.v,
                                                  group.intervals, bound))


def priority(group, u, n):
    y = group.a*u + group.b*group.v
    return abs(y*y - group.k*n*group.v**2) // group.a, group.poly, group.v, u


def exact_rank(n, groups, key):
    bound, poly, v, u = key
    # A tie can have up to four integer coordinates per polynomial/denominator.
    rank = cutoff_count(n, groups, bound - 1)
    for g in groups:
        if (g.poly, g.v) > (poly, v):
            continue
        for square in {g.k*n*g.v*g.v + g.a*bound, g.k*n*g.v*g.v - g.a*bound}:
            if square < 0:
                continue
            r = isqrt(square)
            if r*r != square:
                continue
            for y in {-r, r}:
                candidate, residue = divmod(y - g.b*g.v, g.a)
                if residue or (g.poly, g.v, candidate) > (poly, v, u):
                    continue
                if any(lo <= candidate < lo+width for lo, width in g.intervals):
                    rank += 1
    return rank


def check_intervals():
    # Small cases exercise exact squares, negative centers, overlapping sign
    # intervals at zero, clipped endpoints, and ties across different bands.
    from types import SimpleNamespace
    cases_checked = 0
    bands = [(-13, 9), (-2, 15)]
    for d in (1, 4, 5, 13, 25, 91):
        groups = []
        for a in range(1, 8):
            for b in range(-6, 7):
                if (b*b-d) % a:
                    continue
                for v in (1, 2, 5):
                    g = SimpleNamespace(a=a,b=b,k=1,v=v,poly=len(groups)+1,intervals=bands)
                    groups.append(g)
                    for bound in (0, 1, 3, 8, 25, 182):
                        calculated = {u for lo,hi in norm_intervals(a,b,d,v,bands,bound)
                                      for u in range(lo,hi+1)}
                        expected = {u for lo,width in bands for u in range(lo,lo+width)
                                    if priority(g,u,d)[0] <= bound}
                        if calculated != expected:
                            raise AssertionError((a,b,d,v,bound))
                        cases_checked += 1
        keys = sorted(priority(g,u,d) for g in groups for lo,w in bands for u in range(lo,lo+w))
        for i in sorted({0,len(keys)-1,*range(0,len(keys),53)}):
            if exact_rank(d,groups,keys[i]) != i+1:
                raise AssertionError((d,i,keys[i]))
            cases_checked += 1
    return cases_checked


def solve(n, groups, max_v, labels, native_position):
    selected = [g for g in groups if g.v <= max_v]
    available = sum(g.slots for g in selected)
    candidates = sorted((priority(g,r.u,n),r) for g in selected for r in g.rows)
    equations = multi.Kernel()
    for key,row in candidates:
        split = equations.offer(n,row)
        if split:
            divisor, support = split
            if {divisor,n//divisor} != labels or n % divisor:
                raise ArithmeticError("invalid factor")
            rank = exact_rank(n,selected,key)
            if not 1 <= rank <= available:
                raise ArithmeticError("rank outside available positions")
            return (available,rank,int(native_position<=rank),*key,len(support),
                    len({r.rank for r in support}),min(divisor,n//divisor))
    return (available,0,int(native_position<=available),"","","","",0,0,0)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("streams",type=Path,nargs="+")
    ap.add_argument("--manifest",type=Path,required=True)
    ap.add_argument("--native",type=Path,nargs="+",required=True)
    ap.add_argument("--output",type=Path,required=True)
    args = ap.parse_args()
    print("Integer interval and rank checks:",check_intervals(),flush=True)
    with args.manifest.open() as src:
        labels = {r["n_hex"]:{int(r["p_hex"],16),int(r["q_hex"],16)}
                  for r in csv.DictReader(src,delimiter="\t")}
    native = {}
    for path in args.native:
        with path.open() as src:
            for r in csv.DictReader(src,delimiter="\t"):
                pos = int(r["positions_to_factor"])
                if pos < 1 or r["n_hex"] in native:
                    raise ValueError("missing or ambiguous native stopping point")
                native[r["n_hex"]] = pos
    seen = set()
    with args.output.open("w") as dest:
        w = csv.writer(dest,delimiter="\t",lineterminator="\n")
        w.writerow("seed id bits n_hex max_v native_position available ordered_position native_by_stop_or_cap abs_q poly v u witness_size witness_denominators smaller_factor".split())
        for stream in args.streams:
            for header, groups in cases(stream):
                hx = header[-1]
                if hx in seen or hx not in native:
                    raise ValueError("duplicated or unrecognized geometry input")
                seen.add(hx)
                n = int(hx,16)
                prepare(n,groups)
                for vmax in (1,4,16):
                    w.writerow([*header,vmax,native[hx],*solve(n,groups,vmax,labels[hx],native[hx])])
    if seen != native.keys():
        raise ValueError("missing geometry controls")


if __name__ == "__main__":
    main()
