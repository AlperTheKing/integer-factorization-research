"""Exact existence test for two products of three positive labels at most 16384."""
import argparse
import csv
import functools
import math
import sys

from lattice_verify import PANEL, in_box, run_rust, table

LIMIT = 16384
BOX = LIMIT ** 3
PRIMES = [p for p in range(2, LIMIT + 1)
          if all(p % d for d in range(2, math.isqrt(p) + 1))]
ALLOW = math.lcm(*range(1, LIMIT + 1)) ** 3
PRIME_SET = set(PRIMES)


@functools.lru_cache(maxsize=8192)
def three_factors(value, prime_only=False):
    if value == 1 or (value <= LIMIT and (not prime_only or value in PRIME_SET)):
        return 1, 1, value
    if ALLOW % value:
        return None
    n = value
    primes = []
    for p in PRIMES:
        if p * p > n:
            break
        while n % p == 0:
            primes.append(p)
            n //= p
    if n > 1:
        primes.append(n)
    if prime_only:
        if len(primes) > 3 or any(p > LIMIT for p in primes):
            return None
        return tuple([1] * (3 - len(primes)) + primes)
    primes.reverse()

    def search(k, bins):
        if k == len(primes):
            return bins
        p = primes[k]
        for i, product in enumerate(bins):
            if i > 0 and bins[i - 1] == product:
                continue
            if product * p > LIMIT:
                continue
            slot = list(bins)
            slot[i] *= p
            result = search(k + 1, tuple(sorted(slot)))
            if result:
                return result
        return None

    result = search(0, (1, 1, 1))
    if result:
        assert math.prod(result) == value and max(result) <= LIMIT
    return result


def witness(n, roots, prime_only):
    for row in sorted(roots, key=lambda r: int(r["height"])):
        z = int(row["z"])
        for a, b in in_box(n, z, BOX):
            if a <= 0:
                continue
            factors_a = three_factors(a, prime_only)
            if not factors_a:
                continue
            factors_b = three_factors(b, prime_only)
            if factors_b:
                assert (a - b * z) % n == 0
                e = n - 1
                e //= e & -e
                assert pow(a, e, n) == pow(b, e, n) and a != b
                return row, factors_a, factors_b
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable")
    parser.add_argument("--prime-only", action="store_true")
    args = parser.parse_args()
    panel = PANEL.read_text()
    roots = table(run_rust(args.executable, panel, "--all-orders", "--roots"))
    bounded = {}
    for row in roots:
        if int(row["height"]) <= BOX:
            bounded.setdefault(row["n_hex"], []).append(row)
    out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    out.writerow(["seed", "id", "bits", "n_hex", "scope", "roots_in_box", "found",
                  "order_p", "order_q", "a1", "a2", "a3", "b1", "b2", "b3"])
    for case in table(panel):
        key = case["n_hex"]
        n = int(key, 16)
        for equal in (True, False):
            roots = bounded.get(key, [])
            filtered = [r for r in roots if (r["order_p"] == r["order_q"]) == equal]
            hit = witness(n, filtered, args.prime_only)
            detail = [hit[0]["order_p"], hit[0]["order_q"], *hit[1], *hit[2]] if hit else ["-"] * 8
            out.writerow([case["seed"], case["id"], case["bits"], key,
                          "equal" if equal else "unequal", len(filtered), int(bool(hit)), *detail])
            sys.stdout.flush()


if __name__ == "__main__":
    main()
