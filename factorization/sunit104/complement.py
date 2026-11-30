"""Find strongly smooth numerators in short intervals by enumerating complementary divisors."""
import argparse
from collections import Counter
import csv
from math import gcd, isqrt, lcm, prod
from pathlib import Path
import sys

from dictionary import toy_panel


def primes_up_to(bound):
    return [p for p in range(2, bound + 1) if all(p % t for t in range(2, isqrt(p) + 1))]


def parity(n, primes):
    """Return the parity mask of a smooth positive n; otherwise return None."""
    mask = 0
    for i, p in enumerate(primes, 1):
        while n % p == 0:
            n //= p
            mask ^= 1 << i
    return mask if n == 1 else None


def dependencies(n, rows):
    pivots = {}
    splits = []
    for i, (_, _, _, mask) in enumerate(rows):
        support = 1 << i
        while mask:
            bit = mask.bit_length() - 1
            if bit not in pivots:
                pivots[bit] = mask, support
                break
            m, s = pivots[bit]
            mask ^= m
            support ^= s
        else:
            selected = [r for j, r in enumerate(rows) if support >> j & 1]
            a = prod(u for u, _, _, _ in selected)
            b = prod(d for _, _, d, _ in selected)
            assert b > 0 and (a - b) % n == 0
            t = isqrt(a * b)
            assert t * t == a * b
            root = t * pow(b, -1, n) % n
            assert root * root % n == 1
            factor = gcd(root - 1, n)
            if 1 < factor < n:
                splits.append((root, factor, [(u, v, d) for u, v, d, _ in selected]))
    return len(rows) - len(pivots), splits


def dense_check(n, v, half, base, ceiling, expected):
    """Independently divide the entire numerical interval by every prime in the base."""
    lower = n*v - half
    rest = list(range(lower, lower + 2*half + 1))
    for p in base:
        for i in range((-lower) % p, len(rest), p):
            while rest[i] % p == 0:
                rest[i] //= p
    ordinary = {lower+i for i, r in enumerate(rest) if r == 1}
    strong = {u for u in ordinary if ceiling % u == 0}
    assert expected == strong
    def eligible(u):
        return u != n*v and gcd(u, v) == 1 and parity(abs(u-n*v), base) is not None
    return len(ordinary), len(strong), sum(map(eligible, ordinary)), sum(map(eligible, strong))


def audit(n, bound, half, cap, verify_denominator=None):
    primes = primes_up_to(bound)
    ceiling = lcm(*range(1, bound + 1))
    assert half < n and all(n % p for p in primes)
    count = Counter(inputs=1)
    seen, rows = set(), []
    for v in range(1, 9):
        x = n*v
        lo = (ceiling + x + half - 1) // (x + half)
        hi = ceiling // (x - half)
        candidates = max(0, hi - lo + 1)
        count["all_intervals"] += 1
        if candidates > cap:
            count["deferred"] += 1
            continue
        count["covered"] += 1
        count["dense_positions"] += 2*half+1
        count["empty_intervals"] += candidates == 0
        count["complements"] += candidates
        us = set()
        for w in range(lo, hi + 1):
            if ceiling % w:
                continue
            u = ceiling // w
            us.add(u)
            d = u - x
            assert abs(d) <= half
            if d == 0 or gcd(u, v) != 1:
                continue
            mask = parity(abs(d), primes)
            if mask is None:
                continue
            # Since gcd(u,n*v)=1, (u,|d|) is already a reduced fraction.
            key = (d < 0, min(u, abs(d)), max(u, abs(d)))
            if key in seen:
                continue
            seen.add(key)
            rows.append((u, v, d, parity(u, primes) ^ mask ^ (d < 0)))
        count["strong_numerators"] += len(us)
        if v == verify_denominator:
            comparison = dense_check(n, v, half, primes, ceiling, us)
            print("direct_check", n, v, *comparison, sep="\t", file=sys.stderr)
    deps, successes = dependencies(n, rows)
    count["relations"] = len(rows)
    count["dependencies"] = deps
    count["split_inputs"] = int(bool(successes))
    return count, successes


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--per-input", action="store_true", help="print each input separately")
    a = ap.parse_args()
    normal = Path(__file__).resolve().parents[1] / "tifa104/joint_holdout-inputs.tsv"
    with normal.open() as f:
        panel = list(csv.DictReader(f, delimiter="\t"))
    normal_check = next(int(r["n_hex"], 16) for r in panel if r["bits"] == "104")
    cases = [("positive", 667, 23, 29, 13, 96, 1024, 1)]
    cases.extend(("toy", n, p, q, 19, 256, 1024, None) for _, n, p, q in toy_panel())
    for row in panel:
        n, p, q = (int(row[k],16) for k in ("n_hex","p_hex","q_hex"))
        cases.append(("normal", n, p, q, 127, 65536, 1024, 1 if n==normal_check else None))
    fields = ("inputs all_intervals covered deferred empty_intervals dense_positions complements "
              "strong_numerators relations dependencies split_inputs").split()
    sums = {}
    out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    out.writerow(["panel", "bits", *(["n"] if a.per_input else []), *fields])
    for label, n, p, q, bound, half, cap, check in cases:
        tally, successes = audit(n, bound, half, cap, check)
        assert p*q == n and all(g in (p,q) for _,g,_ in successes)
        if label == "positive":
            assert any(root==231 and g==23 for root,g,_ in successes)
        group = label, n.bit_length()
        sums.setdefault(group, Counter()).update(tally)
        if a.per_input:
            out.writerow([*group, n, *(tally[k] for k in fields)])
    if not a.per_input:
        for group, tally in sums.items():
            out.writerow([*group, *(tally[k] for k in fields)])


if __name__ == "__main__":
    main()
