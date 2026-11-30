"""Exact nearest smooth numerators for a prescribed divisor of u-vN, on public toys."""
from bisect import bisect_left
import argparse
from collections import Counter, defaultdict
import csv
from math import gcd, isqrt, prod
from random import Random
import sys

PRIMES = (2, 3, 5, 7, 11, 13)
UNIT_PRIMES = (7, 11, 13)
WIDTHS = (16, 20, 24, 28, 32, 36)


def toy_panel():
    rng = Random(154259)
    for bits in WIDTHS:
        def draw_prime():
            while True:
                p = rng.randrange(1 << (bits // 2 - 1), 1 << (bits // 2)) | 1
                if all(p % d for d in range(3, isqrt(p) + 1, 2)):
                    return p
        group = set()
        while len(group) < 4:
            p, q = sorted((draw_prime(), draw_prime()))
            n = p * q
            if p != q and n.bit_length() == bits and n not in group:
                group.add(n)
                yield bits, n, p, q


def unit_smooths(limit):
    values = [1]
    for p in UNIT_PRIMES:
        old = values[:]
        power = p
        while power <= limit:
            values.extend(v * power for v in old if v <= limit // power)
            power *= p
    return sorted(values)


def valuations(z):
    exponents = []
    for p in PRIMES:
        e = 0
        while z % p == 0:
            e += 1
            z //= p
        exponents.append(e)
    return tuple(exponents) if z == 1 else None


def reachable_classes(v):
    generators = [p for p in UNIT_PRIMES if v % p]
    classes = {1}
    while True:
        extended = classes | {s * p % 30 for s in classes for p in generators}
        if extended == classes:
            return classes
        classes = extended


def kernel(witnesses, n):
    basis, dependent, productive, factor = {}, 0, 0, 0
    for i, (sign, exponents) in enumerate(witnesses):
        mask = sign | sum((e % 2) << (j + 1) for j, e in enumerate(exponents))
        support = 1 << i
        while mask:
            top = mask.bit_length() - 1
            if top not in basis:
                basis[top] = (mask, support)
                break
            m, s = basis[top]
            mask ^= m
            support ^= s
        else:
            chosen = [row for j, row in enumerate(witnesses) if support >> j & 1]
            totals = list(map(sum, zip(*(exps for _, exps in chosen))))
            assert sum(s for s, _ in chosen) % 2 == 0 and all(e % 2 == 0 for e in totals)
            root = prod(pow(p, e // 2, n) for p, e in zip(PRIMES, totals)) % n
            assert root * root % n == 1
            dependent += 1
            g = gcd(root - 1, n)
            if 1 < g < n:
                productive += 1
                factor = g
    return len(basis), dependent, productive, factor


def collect(n, modulus, buckets, numerators_count, denominators, quotas=None):
    stats = Counter()
    witnesses = {}
    counts = []
    for v in denominators:
        target = n * v
        seq = buckets[target % modulus]
        center = bisect_left(seq, target)
        for side in (range(center - 1, -1, -1), range(center, len(seq))):
            admitted = 0
            quota = 2 if quotas is None else quotas[len(counts)]
            for i in side:
                if admitted == quota:
                    break
                u = seq[i]
                stats["neighbors_scanned"] += 1
                if gcd(u, v) != 1:
                    continue
                admitted += 1
                d = u - target
                # Every input prime exceeds the entire smoothness base.
                assert d and gcd(u, n) == 1 and d % modulus == 0
                stats["residuals_tested"] += 1
                ev = valuations(abs(d))
                if ev is not None:
                    eu = valuations(u)
                    exponents = tuple(a - b for a, b in zip(eu, ev))
                    sign = int(d < 0)
                    # Identify the same signed rational relation and its inverse.
                    if next((x for x in exponents if x), 0) < 0:
                        exponents = tuple(-x for x in exponents)
                    image = sign, exponents
                    assert prod(pow(p, e, n) for p, e in zip(PRIMES, exponents)) % n == (-1)**sign % n
                    witnesses.setdefault(image, (u, v, d))
            counts.append(admitted)
            stats["boundary_shortfall"] += 2 - admitted
    rank, deps, factors, g = kernel(list(witnesses), n)
    assert rank + deps == len(witnesses)
    return [numerators_count, len(denominators), stats["neighbors_scanned"],
            stats["residuals_tested"], stats["boundary_shortfall"], len(witnesses),
            rank, deps, factors, g], counts


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--matched", action="store_true",
                    help="cap both arms to the common available proposals per side of each target")
    args = ap.parse_args()
    panels = list(toy_panel())
    vs = unit_smooths(256)
    us = unit_smooths(2 * max(n for _, n, _, _ in panels) * max(vs))
    buckets = {1: {0: us}, 30: defaultdict(list)}
    for u in us:
        buckets[30][u % 30].append(u)
    groups = {v: reachable_classes(v) for v in vs}
    unreachable = sum(n * v % 30 not in groups[v] for _, n, _, _ in panels for v in vs)
    print(f"{unreachable} algebraically unreachable indexed buckets", file=sys.stderr)
    # Separate positive control: 49² - 30² = 19*79. The indexed arm finds it
    # using only n; this constructed integer is outside the randomized panel.
    assert collect(1501,30,buckets[30],len(us),vs)[0][-1] == 19
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow("bits n p q modulus numerator_entries denominators neighbors_scanned residuals_tested boundary_shortfall distinct_relations rank dependencies productive_basis found_factor".split())
    for bits, n, p, q in panels:
        indexed, capacities = collect(n, 30, buckets[30], len(us), vs)
        ordinary, _ = collect(n, 1, buckets[1], len(us), vs, capacities if args.matched else None)
        if args.matched:
            assert ordinary[3] == indexed[3]
        for m in (1, 30):
            metrics = ordinary if m == 1 else indexed
            assert metrics[-1] in (0, p, q)
            writer.writerow([bits, n, p, q, m, *metrics])


if __name__ == "__main__":
    main()
