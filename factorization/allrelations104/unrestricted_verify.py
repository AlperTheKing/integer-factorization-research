"""Independently certify the exact unrestricted stopping position using the two known prime labels."""
import argparse
import csv
import gzip
from collections import Counter
from itertools import groupby, zip_longest
from math import gcd, prod
from pathlib import Path
from prefix_verify import check_boundary, signature, small_factors


def records(path, stops):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt") as f:
        for line in f:
            tag = line[0]
            if tag == "I":
                nhex = line.split()[4]
                stop = stops[nhex]
                pol, index, length = 0, 0, 0
            elif tag == "P":
                if index != length:
                    raise ValueError("incomplete preceding polynomial")
                length, disp, a, b, k, _, _, *base = map(int, line.split()[1:])
                pol += 1
                index = 0
                geometry = a, b, k, disp, base
            elif tag == "U":
                if (pol, index) <= stop:
                    fields = list(map(int, line.split()[1:]))
                    if not len(fields) % 2 or fields[0] != index:
                        raise ValueError("incomplete or unordered row")
                    yield nhex, pol, index, geometry, tuple(zip(fields[1::2], fields[2::2]))
                index += 1
            elif tag == "Z":
                if (pol, index - 1) < stop or index > length:
                    raise ValueError("unrestricted prefix ended before the claimed stop")
            else:
                raise ValueError(f"unexpected record {tag}")


def cases(args, stops):
    return groupby(records(args.trace, stops), key=lambda r: r[0])


def run(args):
    with args.labels.open() as f:
        labels = {r["n_hex"]: (int(r["p_hex"], 16), int(r["q_hex"], 16))
                  for r in csv.DictReader(f, delimiter="\t")}
    with args.ledger.open() as f:
        stops = {}
        for r in csv.DictReader(f, delimiter="\t"):
            n = r["n_hex"]
            if n in stops:
                raise ValueError("duplicate stop")
            stops[n] = int(r["first_factor_poly"]), int(r["first_factor_index"])
    visited = set()
    with args.output.open("w") as f:
        out = csv.writer(f, delimiter="\t", lineterminator="\n")
        out.writerow("n_hex first_poly first_index rows earlier_rows_pruned distinct_rows_remaining nullity_before nullity_at".split())
        for first, second in zip_longest(cases(args, stops), cases(args, stops)):
            nhex, pass_one = first
            if second[0] != nhex or nhex in visited:
                raise ValueError("case mismatch")
            visited.add(nhex)
            n = int(nhex, 16)
            p, q = labels[nhex]
            if p*q != n or p >= q:
                raise ValueError("invalid labels")
            cp, cq = signature(p), signature(q)
            def character(y, negative, exponents):
                return cp(y, negative, exponents) ^ cq(y, negative, exponents)

            # If an odd external prime appears in just one row of this prefix,
            # that row cannot take part in any integer square in this prefix.
            frequency = Counter()
            count = 0
            for _, _, _, _, factors in pass_one:
                frequency.update(ell for ell, e in factors if e % 2)
                count += 1
            before, last, pruned = {}, None, 0
            for _, pol, index, geom, outside in second[1]:
                a, b, k, disp, base = geom
                y = abs(a*(index - disp) + b)
                if gcd(y, n) != 1:
                    raise ValueError("nonunit requires direct gcd handling")
                if any(frequency[ell] == 1 and e % 2 for ell, e in outside):
                    pruned += 1
                    continue
                rhs = y*y - k*n
                residual = prod(ell**e for ell, e in outside)
                factors = tuple(sorted(small_factors(rhs, residual, base) + outside))
                relation = rhs < 0, factors
                if (pol, index) == stops[nhex]:
                    last = y, relation
                elif before.setdefault(y, relation) != relation:
                    raise ValueError("repeated square root has inconsistent factorization")
            nullities = check_boundary(before, last, character)
            out.writerow([nhex, *stops[nhex], count, pruned, len(before), *nullities])
            f.flush()
    if visited != set(stops):
        raise ValueError("missing inputs")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ("labels", "trace", "ledger", "output"):
        ap.add_argument(arg, type=Path)
    run(ap.parse_args())
