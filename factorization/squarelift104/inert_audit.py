"""Certify when repeated rational square roots cannot advance a fixed MPQS prefix."""
import argparse
import csv
import sys
from itertools import groupby
from math import gcd, isqrt, prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "allrelations104"))
from oracle_replay import Relation
from oracle_unrestricted import peel
from unrestricted_verify import records


def ledger(path):
    with path.open() as stream:
        return {r["n_hex"]: r for r in csv.DictReader(stream, delimiter="\t")}


def primes_through(bound):
    primes = []
    for n in range(2, bound + 1):
        if all(n % p for p in primes if p <= isqrt(n)):
            primes.append(n)
    return primes


def reduce_mask(mask, source, pivots):
    while mask:
        top = mask.bit_length() - 1
        if top not in pivots:
            pivots[top] = mask, source
            return None
        pivot, other = pivots[top]
        mask ^= pivot
        source ^= other
    return source


def factors_at_root(core, source, n):
    numerator = product = 1
    while source:
        bit = source & -source
        row = core[bit.bit_length() - 1]
        numerator *= row.y
        product *= row.rhs
        source ^= bit
    if product <= 0:
        raise ValueError("signed dependency has nonpositive norm product")
    denominator = isqrt(product)
    if denominator * denominator != product or gcd(numerator * denominator, n) != 1:
        raise ValueError("invalid rational square root or nonunit")
    factors = [gcd(numerator - denominator, n), gcd(numerator + denominator, n)]
    return numerator, {f for f in factors if 1 < f < n}


def inert_parity(numerator, inert_primes):
    mask = 0
    for j, p in enumerate(inert_primes):
        while numerator % p == 0:
            numerator //= p
            mask ^= 1 << j
    return mask


def audit(rows, expected, boundary, primes):
    n = int(expected["n_hex"], 16)
    cutoff = int(expected["first_factor_poly"]), int(expected["first_factor_index"])
    unique = set()
    positions, outside = [], []
    multiplier = base = None
    count = 0
    for _, poly, index, geom, factors in rows:
        a, b, k, disp, fb = geom
        if multiplier is None:
            multiplier, base = k, fb
        elif k != multiplier or fb != base:
            raise ValueError("trajectory changed base or multiplier")
        y = abs(a * (index - disp) + b)
        count += 1
        if y in unique:
            continue
        unique.add(y)
        if gcd(y, n) != 1:
            raise ValueError("nonunit left side")
        positions.append((poly, index, y, prod(p**e for p, e in factors)))
        outside.append(tuple(p for p, e in factors if e % 2))
    if count != int(expected["positions_to_factor"]) or positions[-1][:2] != cutoff:
        raise ValueError("incomplete trace or repeated productive row")
    keep = peel(outside)
    columns = {p: j + 1 for j, p in enumerate(sorted(set(base)))}
    inert_primes = [p for p in primes if p > 2 and pow(k * n, (p - 1) // 2, p) == p - 1]
    pivots, inert_basis = {}, {}
    core = []
    nullity = 0
    first = None
    for (poly, index, y, residual), atoms, alive in zip(positions, outside, keep):
        if not alive:
            continue
        row = Relation(y, y * y - k * n, residual, base)
        mask = row.parity(columns)
        for p in atoms:
            mask ^= 1 << columns.setdefault(p, len(columns) + 1)
        source = reduce_mask(mask, 1 << len(core), pivots)
        core.append(row)
        if source is None:
            continue
        if first is None:
            first = poly, index
        numerator, factors = factors_at_root(core, source, n)
        if (poly, index) == cutoff:
            if factors != {int(expected["factor"]), int(expected["cofactor"])}:
                raise ValueError("final dependency disagrees with known boundary")
            if int(boundary["nullity_before"]) != nullity:
                raise ValueError("kernel dimension differs from independent CRT audit")
            return (expected["seed"], expected["id"], expected["bits"], expected["n_hex"],
                    k, count, *first, *cutoff, nullity, len(inert_basis),
                    ",".join(str(inert_primes[j]) for j in sorted(inert_basis)) or "-")
        if factors:
            raise ValueError("earlier classical split")
        nullity += 1
        reduce_mask(inert_parity(numerator, inert_primes), 0, inert_basis)
    raise ValueError("missing productive dependency at boundary")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("stream", "unrestricted_ledger", "crt_ledger", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--prime-bound", default=1021, type=int)
    args = parser.parse_args()
    stops = ledger(args.unrestricted_ledger)
    boundary = ledger(args.crt_ledger)
    coords = {n: (int(r["first_factor_poly"]), int(r["first_factor_index"])) for n, r in stops.items()}
    if set(stops) != set(boundary):
        raise ValueError("ledgers disagree on inputs")
    primes = primes_through(args.prime_bound)
    seen = set()
    with args.output.open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("seed id bits n_hex multiplier positions_through_split first_null_poly "
                         "first_null_index split_poly split_index nullity_before inert_rank pivot_primes").split())
        for n, rows in groupby(records(args.stream, coords), key=lambda r: r[0]):
            if n in seen:
                raise ValueError("repeated input")
            seen.add(n)
            writer.writerow(audit(rows, stops[n], boundary[n], primes))
            stream.flush()
    if seen != set(stops):
        raise ValueError("missing inputs")
