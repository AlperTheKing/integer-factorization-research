"""Evaluate all 625 prefix allocations of four completely factored four-polynomial streams."""
import argparse
import csv
import itertools
import sys
from math import gcd
from pathlib import Path

from frontier import (Polynomial, add_weighted, direct_productive, encode_row, positions,
                      rows_of, signature, small_factors, square_witness)
from replay import peel, trace


def encode_all(n, p, q, families):
    if p*q != n or p >= q or any(len(family) != 4 for family in families):
        raise ValueError("incorrect synthetic labels or partial trajectories")
    union = {l for family in families for poly in family for l in poly.base}
    outside = [tuple(l for l, e in factors if e % 2 and l not in union)
               for family in families for poly in family for _, _, factors in poly.raw]
    alive = iter(peel(outside))
    cp, cq = signature(p), signature(q)
    columns = {-1: 1}
    result = []
    for family in families:
        polys = []
        for poly in family:
            rows = []
            for index, rem, extra in poly.raw:
                y = abs(poly.a*(index-poly.disp) + poly.b)
                if gcd(n, y) != 1:
                    raise ValueError("nonunit requires separate direct gcd")
                if next(alive):
                    rhs = y*y - poly.k*n
                    factors = small_factors(rhs, rem, poly.base) + extra
                    rows.append(encode_row(y, rhs, index, factors, cp, cq, columns))
            polys.append(Polynomial(poly.length, rows))
        result.append(polys)
    return result


def sweep(families):
    complete = (row for family in families for row in rows_of(family, 4))
    if not direct_productive(complete):
        return None, [0]*5
    costs = [positions(f) for f in families]
    fourth = {}
    for ordinal, poly in enumerate(families[3], 1):
        for row in poly.rows:
            add_weighted(fourth, row.vector, ordinal)
    best = None
    eligible = [0]*5
    checked = 0
    for i, j, k in itertools.product(range(5), repeat=3):
        pivots = fourth.copy()
        for f, h in zip(families[:3], (i,j,k)):
            for row in rows_of(f, h):
                add_weighted(pivots, row.vector, 0)
        first = pivots.get(0, (0, None))[1]
        checked += 5
        for h in ([4] if first is None else [first] if first == 0 else [first-1,first]):
            trial = itertools.chain.from_iterable(rows_of(f, stop)
                                                   for f, stop in zip(families,(i,j,k,h)))
            if direct_productive(trial) != (first is not None and h >= first):
                raise ValueError("four-stream threshold failed direct elimination")
        if first is not None:
            for fourth_length in range(first, 5):
                lengths = i, j, k, fourth_length
                active = sum(bool(v) for v in lengths)
                cost = sum(a[b] for a,b in zip(costs,lengths))
                eligible[active] += 1
                choice = cost, active, lengths
                if best is None or choice < best:
                    best = choice
    if checked != 625:
        raise ValueError("incomplete prefix lattice")
    return best, eligible


def run(args):
    with args.labels.open() as f:
        labels = {r["n_hex"]: (int(r["p_hex"],16), int(r["q_hex"],16))
                  for r in csv.DictReader(f,delimiter="\t")}
    with args.rank1_cost.open() as f:
        reference = {r["n_hex"]: int(r["positions"]) for r in csv.DictReader(f, delimiter="\t")
                     if r["method"]=="paint" and r["policy"]=="unrestricted"}
    out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    out.writerow("seed id bits n_hex allocations productive_one productive_two productive_three productive_four rank1_positions optimal_positions lengths p q witness".split())
    for bundle in itertools.zip_longest(*(trace(path,i,True) for i,path in enumerate(args.traces,1))):
        if None in bundle or len({r[0] for r in bundle}) != 1:
            raise ValueError("asynchronous traces")
        key = bundle[0][0]
        hx = key[3]
        n, (p,q) = int(hx,16), labels[hx]
        families = encode_all(n,p,q,[g[1] for g in bundle])
        best, totals = sweep(families)
        fixed = [*key,625,*totals[1:],reference[hx]]
        if best is None:
            out.writerow([*fixed,"-","-","-","-","-"])
        else:
            cost, _, lengths = best
            for k, count in enumerate(lengths):
                if count:
                    previous = list(lengths)
                    previous[k] -= 1
                    candidates = itertools.chain.from_iterable(rows_of(f, h) for f,h in zip(families,previous))
                    if direct_productive(candidates):
                        raise ValueError("selected allocation is not minimal")
            factor, witness = square_witness(n, families, lengths)
            if factor not in (p,q):
                raise ValueError("wrong split")
            out.writerow([*fixed,cost,",".join(map(str,lengths)),p,q,witness])
        sys.stdout.flush()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ("labels", "rank1_cost"):
        ap.add_argument(arg,type=Path)
    ap.add_argument("traces",nargs=4,type=Path)
    run(ap.parse_args())
