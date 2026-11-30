"""Independently check every stopping position using local square-root signs."""

import argparse
from bisect import bisect_right
import csv
from math import isqrt, prod
from pathlib import Path
import sys

import norm_chunks as study

sys.path.insert(0, str(study.HERE.parent / "subsum104"))
from unrestricted_oracle import signature


def rank_at_norm(halves, k_n, limit, physical):
    """Count coordinates strictly below the limit, plus ties up to physical."""
    offset = 0
    total = 0
    for sign, width, d, a, b, _ in halves:
        slope = d*a
        intercept = b if sign == 1 else slope-b
        upto = max(0, min(width, physical-offset+1))
        def count(t, w):
            if t < 0:
                return 0
            high = isqrt(k_n + a*t)
            low2 = max(0, k_n - a*t)
            low = isqrt(low2)
            low += low*low != low2
            hits = 0
            for lower, upper in ((low, high), (-high, -max(1,low))):
                start = max(0, -((intercept-lower)//slope))
                end = min(w, (upper-intercept)//slope+1)
                hits += max(0, end-start)
            return hits
        total += count(limit-1, width) + count(limit, upto) - count(limit-1, upto)
        offset += width
    return total


def check(args):
    frames, labels, _ = study.read_frames(args.panel)
    previous = {(int(r["n_hex"],16),r["policy"]):r for r in study.audit.records(args.cases)}
    small = [q for q in range(2,16385) if all(q % d for d in range(2, isqrt(q)+1))]
    result = []
    for n, rough in study.rough_cases(args.rough, frames):
        k, ps, halves = frames[n]
        eligible, outside, starts = study.identify(n, k, ps, halves, rough, args.panel, args.oracle, small)
        values = set()
        for sign, width, d, a, b, c in halves:
            for i in range(width):
                z = d*(i if sign == 1 else -1-i)
                values.add(abs((a*z+2*b)*z+c))
        assert len(values) == starts[-1]
        cp, cq = map(signature, labels[n])
        masks = []
        columns = {}
        for pos, u, residual, v in eligible:
            odd = outside[residual]
            square_root = isqrt(residual // prod(odd))
            assert square_root**2 * prod(odd) == residual
            y = u * pow(square_root, -1, n) % n
            left = abs(v) // residual
            exponents = [(q, 1) for q in odd]
            for p in ps:
                if left % p == 0:
                    e = 0
                    while left % p == 0:
                        left //= p
                        e += 1
                    exponents.append((p, e))
            assert left == 1
            bit = cp(y, v<0, exponents) ^ cq(y, v<0, exponents)
            for atom,e in exponents + ([(-1,1)] if v<0 else []):
                if e % 2:
                    bit ^= 1 << columns.setdefault(atom, 1+len(columns))
            masks.append((pos, abs(u), bit))
        for name, rank, _, _ in study.geometry(halves, starts, n):
            basis = {}
            seen = set()
            first = 0
            nullity = 0
            if name == "exact_norm":
                for pos, u, _, v in eligible:
                    h = bisect_right(starts,pos)-1
                    assert abs(v) % halves[h][3] == 0
                    assert rank[pos] == rank_at_norm(halves,k*n,abs(v)//halves[h][3],pos)
            for pos,u,mask in sorted(masks,key=lambda row: rank[row[0]]):
                if u in seen:
                    continue
                seen.add(u)
                while mask > 1:
                    pivot = mask.bit_length()-1
                    if pivot not in basis:
                        basis[pivot] = mask
                        break
                    mask ^= basis[pivot]
                else:
                    nullity += 1
                    if mask and not first:
                        first = rank[pos]
            case = previous[n,name]
            assert nullity == int(case["nullity"]) and bool(first) == (case["factor_hex"] != "-")
            assert (first or starts[-1]) == int(case["positions"])
            result.append([args.panel,f"{n:x}",name,len(seen),nullity,first])
    with args.out.open("w") as f:
        table = csv.writer(f, delimiter="\t", lineterminator="\n")
        table.writerow("panel n_hex policy eligible_rows nullity first_split_rank".split())
        table.writerows(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", choices=("original","fresh"))
    for key in ("rough", "oracle", "cases", "out"):
        parser.add_argument(key,type=Path)
    check(parser.parse_args())
