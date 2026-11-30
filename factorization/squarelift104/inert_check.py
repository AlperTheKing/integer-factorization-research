"""Independently check inert-prime ranks and the ordinary MPQS split boundary."""

import argparse
import csv
import sys
from collections import Counter
from itertools import groupby, zip_longest
from math import gcd, isqrt, prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "allrelations104"))
from prefix_verify import small_factors
from unrestricted_verify import records


def table(path):
    with path.open() as source:
        rows = list(csv.DictReader(source, delimiter="\t"))
    indexed = {r["n_hex"]: r for r in rows}
    if len(rows) != len(indexed):
        raise ValueError("duplicate ledger key")
    return indexed


def insert(pivots, mask, support=0):
    """Return the source dependency if the new row reduces to zero."""
    while mask:
        column = mask.bit_length() - 1
        old = pivots.get(column)
        if old is None:
            pivots[column] = mask, support
            return None
        mask ^= old[0]
        support ^= old[1]
    return support


def factor_from_dependency(n, rows, support):
    v, x = 1, 1
    while support:
        bit = support & -support
        y, rhs = rows[bit.bit_length() - 1]
        x = x * y % n
        v *= rhs
        support ^= bit
    if v <= 0 or (root := isqrt(v))**2 != v:
        raise ValueError("signed product is not a positive rational square")
    ds = {gcd(x + root, n), gcd(x - root, n)}
    return {d for d in ds if 1 < d < n}


def audit_case(key, first, second, stop, crt, labels, primes):
    n = int(key, 16)
    counts, base_set, multipliers = Counter(), set(), set()
    physical = 0
    prev_geom = None
    for _, _, _, geom, outside in first:
        if geom is not prev_geom:
            multipliers.add(geom[2])
            base_set.update(geom[4])
            prev_geom = geom
        counts.update(p for p, e in outside if e % 2)
        physical += 1
    if len(multipliers) != 1 or physical != int(crt["rows"]):
        raise ValueError("geometry or prefix-length mismatch")
    k = multipliers.pop()
    inert = [p for p in primes if pow(k*n, (p-1)//2, p) == p-1]
    singletons = {p for p, count in counts.items() if count == 1 and p not in base_set}

    pivots, augmented, columns = {}, {}, {-1: 0}
    used, rows = set(), []
    null_before = sig_rank = None
    pruned = 0
    for _, polynomial, index, geom, outside in second:
        a, b, _, disp, base = geom
        y = abs(a*(index-disp) + b)
        if gcd(y, n) != 1:
            raise ValueError("nonunit numerator")
        last = (polynomial, index) == stop
        if any(p in singletons and e % 2 for p, e in outside):
            if last:
                raise ValueError("terminal row has a singleton")
            pruned += 1
            continue
        # A fixed multiplier makes the signed rhs a function of the exact |y|.
        if y in used:
            if last:
                raise ValueError("terminal row duplicates a previous rational")
            continue
        if last:
            null_before = len(rows) - len(pivots)
            sig_rank = len(augmented) - len(pivots)
            # The historical CRT ledger includes the terminal row in its total.
            if (len(rows)+1, pruned) != (int(crt["distinct_rows_remaining"]),
                                         int(crt["earlier_rows_pruned"])):
                raise ValueError("deduplication or singleton count differs")
        used.add(y)
        rhs = y*y - k*n
        factors = small_factors(rhs, prod(p**e for p, e in outside), base) + outside
        mask = int(rhs < 0)
        for p, e in factors:
            if e % 2:
                column = columns.setdefault(p, len(columns))
                mask ^= 1 << column
        inert_mask = 0
        value = y
        for j, p in enumerate(inert):
            while value % p == 0:
                value //= p
                inert_mask ^= 1 << j
        rows.append((y, rhs))
        insert(augmented, (mask << len(inert)) | inert_mask)
        support = insert(pivots, mask, 1 << (len(rows)-1))
        factors_found = factor_from_dependency(n, rows, support) if support is not None else set()
        if factors_found != (labels if last else set()):
            raise ValueError("ordinary gcd disagrees with chronological boundary")
    if null_before != int(crt["nullity_before"]) or len(rows)-len(pivots) != int(crt["nullity_at"]):
        raise ValueError("ordinary before/after nullity differs")
    return physical, null_before, sig_rank


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace_dir", type=Path)
    parser.add_argument("--results", type=Path, default=HERE.parent / "results")
    parser.add_argument("--limit", type=int, default=127)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    primes = [p for p in range(3, args.limit+1, 2)
              if all(p % d for d in range(3, isqrt(p)+1, 2))]
    for panel, suffix, check_suffix in [("primary", "", "-crt"), ("replication", "-replication", "-rep-crt")]:
        ledger = table(args.results / f"allrelations104-unrestricted{suffix}.tsv")
        references = table(args.results / f"allrelations104-unrestricted{check_suffix}.tsv")
        if ledger.keys() != references.keys():
            raise ValueError("input sets differ")
        stops = {n: (int(r["first_factor_poly"]), int(r["first_factor_index"])) for n, r in ledger.items()}
        trace = args.trace_dir / f"unrestricted-{panel}.txt"
        def groups():
            return groupby(records(trace, stops), key=lambda row: row[0])
        totals = Counter()
        seen = set()
        for first, second in zip_longest(groups(), groups()):
            key, rows = first
            if key != second[0] or key in seen:
                raise ValueError("input alignment changed")
            seen.add(key)
            r = ledger[key]
            labels = {int(r["factor"]), int(r["cofactor"])}
            if len(labels) != 2 or prod(labels) != int(key, 16):
                raise ValueError("incorrect check labels")
            c = references[key]
            if stops[key] != (int(c["first_poly"]), int(c["first_index"])):
                raise ValueError("stopping position disagrees between ledgers")
            positions, nullity, rank = audit_case(key, rows, second[1], stops[key], c, labels, primes)
            totals.update(cases=1, positions=positions, dependencies=nullity, inert_rank=rank,
                          full=int(nullity == rank), positive_nullity=int(bool(nullity)))
            if args.details or rank != nullity:
                print(panel, key, "nullity", nullity, "inert_rank", rank)
        if seen != set(stops):
            raise ValueError("missing trace input")
        print(panel, "limit", args.limit, dict(totals), flush=True)


if __name__ == "__main__":
    main()
