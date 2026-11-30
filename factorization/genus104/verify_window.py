"""Cross-check all small-image exclusions by directly tabulating possible exponents."""
import csv
import sys
from bisect import bisect_left, bisect_right
from math import gcd, isqrt, lcm
from pathlib import Path


def factor(n):
    out = {}
    p = 2
    while p * p <= n:
        while n % p == 0:
            out[p] = out.get(p, 0) + 1
            n //= p
        p = p + 1 if p == 2 else p + 2
    if n > 1:
        out[n] = 1
    return out


def possible_invariants(k_factors, image_order, max_value):
    """List m such that m/gcd(m,K)=image_order with m<=max_value."""
    v_factors = factor(image_order)
    compulsory = image_order
    for p in v_factors:
        compulsory *= p ** k_factors.get(p, 0)
    if compulsory > max_value:
        return []
    values = [compulsory]
    for p, exponent in k_factors.items():
        if p not in v_factors:
            powers = [p ** j for j in range(exponent + 1)]
            values = [a * b for a in values for b in powers if a * b <= max_value]
    return sorted(a for a in values if a % 2 == 0)


def verify(case_rows, bound):
    k = 2 * lcm(*range(1, bound + 1))
    primes = {int(r[label]) for r in case_rows for label in ("p", "q")}
    intervals = {p: (p + 1 - isqrt(4 * p), p + 1 + isqrt(4 * p)) for p in primes}
    high = max(upper for _, upper in intervals.values())
    k_factors = factor(k)
    best = dict.fromkeys(primes, 9)
    for v in range(1, 9):
        exponents = possible_invariants(k_factors, v, high // 2)
        for u in range(1, 9 // v + 1):
            if v % u or u * v > 8:
                continue
            small = possible_invariants(k_factors, u, isqrt(high))
            for p in primes:
                if best[p] <= u * v:
                    continue
                lower, upper = intervals[p]
                for a in small:
                    if (p - 1) % a:
                        continue
                    left = bisect_left(exponents, max(a, (lower + a - 1) // a))
                    right = bisect_right(exponents, upper // a)
                    if any(exponents[i] % a == 0 for i in range(left, right)):
                        best[p] = u * v
                        break
    for r in case_rows:
        for label in ("p", "q"):
            p = int(r[label])
            observed = int(r[label + "_min_image"])
            # The separate analytic lower bound can exceed nine.
            assert best[p] == min(observed, 9), (p, bound, observed, best[p])
            a, b = (int(r[label + "_image_" + c]) for c in ("n1", "n2"))
            if observed <= 8:
                lower, upper = intervals[p]
                assert a and b and a % 2 == 0 and b % a == 0 and (p-1) % a == 0
                assert lower <= a * b <= upper and a // gcd(a, k) * (b // gcd(b, k)) == observed
    print(f"B={bound}: {len(primes)} prime image bounds agree")


if __name__ == "__main__":
    with Path(sys.argv[1]).open() as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    for bound in sorted({int(row["B"]) for row in rows}):
        verify([row for row in rows if int(row["B"]) == bound], bound)
