"""Certify a necessary exception to the paired uniform endpoint ceiling."""
import csv
import sys
from bisect import bisect_left, bisect_right
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
from math import gcd, isqrt, lcm
from pathlib import Path
from statistics import median


REFERENCE = Path(__file__).resolve().parents[1] / "rust104"
BOUNDS = (8, 16, 24, 32, 64)
MAX_IMAGE = 8
PRIMES = [p for p in range(2, max(BOUNDS) + 1)
          if all(p % d for d in range(2, isqrt(p) + 1))]


@lru_cache(maxsize=None)
def divisor_parts(n):
    """Return balanced, disjoint divisor lists with unique product representation."""
    left, right = [1], [1]
    for p in PRIMES:
        exponents = [1]
        while n % p == 0:
            exponents.append(exponents[-1] * p)
            n //= p
        if len(exponents) == 1:
            continue
        if len(left) > len(right):
            left, right = right, left
        left = [v * w for v in left for w in exponents]
    assert n == 1
    if len(left) > len(right):
        left, right = right, left
    return sorted(left), sorted(right)


def divisors(n):
    left, right = divisor_parts(n)
    return sorted(x * y for x in left for y in right)


def find_witness(p, limit, small_limit):
    radius = isqrt(4 * p)
    lo, hi = p + 1 - radius, p + 1 + radius
    for a in divisors(gcd(small_limit, p - 1)):
        if a % 2 or a * a > hi:
            continue
        lower = (lo + a * a - 1) // (a * a)
        upper = hi // (a * a)
        if lower > upper:
            continue
        small, large = divisor_parts(limit // a)
        for x in small:
            if x > upper:
                break
            i = bisect_left(large, (lower + x - 1) // x)
            if i < len(large) and x * large[i] <= upper:
                b = a * x * large[i]
                assert limit % b == 0 and b % a == 0 and lo <= a * b <= hi
                return a, b
    return 0, 0


def image_lower_bound(p, limit):
    """Exclude smaller |limit*G| via possible invariant pairs of the image group."""
    radius = isqrt(4 * p)
    hasse_lo = p + 1 - radius
    max_kernel_size = limit * gcd(limit, p - 1)
    simple = (hasse_lo + max_kernel_size - 1) // max_kernel_size
    for size in range(1, MAX_IMAGE + 1):
        if size < simple:
            continue
        for u in range(1, isqrt(size) + 1):
            v, rest = divmod(size, u)
            if rest or v % u:
                continue
            a, b = find_witness(p, limit * v, limit * u)
            if a:
                assert a // gcd(a, limit) * (b // gcd(b, limit)) == size
                return simple, size, a, b
    return simple, max(MAX_IMAGE + 1, simple), 0, 0


def reference_witness(p, candidates):
    """Independent search over sorted possible exponents for the four smaller bounds."""
    radius = isqrt(4 * p)
    lo, hi = p + 1 - radius, p + 1 + radius
    for a in candidates:
        if a % 2 or (p - 1) % a or a * a > hi:
            continue
        start = bisect_left(candidates, (lo + a - 1) // a)
        stop = bisect_right(candidates, hi // a)
        if any(b % a == 0 for b in candidates[start:stop]):
            return True
    return False


def rows(name):
    with (REFERENCE / name).open() as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def main():
    times = defaultdict(dict)
    for row in rows("replication_external.tsv"):
        assert row["flint_fallback"] == "0"
        reps = times[int(row["n_hex"], 16)]
        rep = int(row["rep"])
        assert rep not in reps
        reps[rep] = int(row["wall_ns"])
    inputs = rows("replication_inputs.tsv")
    assert len(times) == len(inputs) == 132
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow("B bits n p q p_n1 p_n2 q_n1 q_n2 mpqs_ns p_simple q_simple p_min_image q_min_image p_image_n1 p_image_n2 q_image_n1 q_image_n2".split())
    for bound in BOUNDS:
        limit = 2 * lcm(*range(1, bound + 1))
        reference = divisors(limit) if bound <= 32 else None
        for row in inputs:
            n, p, q = [int(row[key + "_hex"], 16) for key in ("n", "p", "q")]
            assert p * q == n and set(times[n]) == set(range(9))
            detailed = [image_lower_bound(r, limit) for r in (p, q)]
            result = [(a, b) if size == 1 else (0, 0) for _, size, a, b in detailed]
            if reference:
                for r, (a, b) in zip((p, q), result):
                    assert bool(a) == reference_witness(r, reference)
            writer.writerow((bound, n.bit_length(), n, p, q, *result[0], *result[1],
                             median(times[n].values()), detailed[0][0], detailed[1][0],
                             detailed[0][1], detailed[1][1], *detailed[0][2:], *detailed[1][2:]))


def summarize(path):
    with path.open() as handle:
        data = list(csv.DictReader(handle, delimiter="\t"))
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow("B eligible_primes eligible_inputs eligible_ns total_ns basic_speed_max simple_speed_max image_speed_max image_coverage_max four_attempt_speed_max".split())
    for bound in BOUNDS:
        eligible_primes = eligible_inputs = eligible_weight = total = 0
        covered = [Fraction() for _ in range(3)]
        four_miss = Fraction()
        for row in data:
            if int(row["B"]) != bound:
                continue
            singles = [int(row[key + "_n1"]) != 0 for key in ("p", "q")]
            eligible_primes += sum(singles)
            eligible_inputs += any(singles)
            wt = int(row["mpqs_ns"])
            eligible_weight += wt * any(singles)
            total += wt
            basic = [1 if eligible else 2 for eligible in singles]
            simple = [max(v, int(row[key + "_simple"])) for v, key in zip(basic, ("p","q"))]
            exact = [int(row[key + "_min_image"]) for key in ("p","q")]
            for index, bounds in enumerate((basic, simple, exact)):
                u, v = (Fraction(1, z) for z in bounds)
                s = u + v - 2 * u * v
                coverage_bound = 1 if max(u, v) == 1 else 1 - (1 - s) ** 2
                covered[index] += wt * coverage_bound
                if index == 2:
                    four_miss += wt * (1 - coverage_bound) ** 4
        ratios = [float(total / (total - value)) for value in covered]
        writer.writerow((bound, eligible_primes, eligible_inputs, eligible_weight, total,
                         *ratios, float(covered[-1] / total), float(total / four_miss)))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        main()
    else:
        summarize(Path(sys.argv[1]))
