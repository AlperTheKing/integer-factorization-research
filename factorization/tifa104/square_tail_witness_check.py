"""Verify two-large-prime square dependencies directly from polynomial positions."""

import argparse
import csv
import gzip
import sys
from bisect import bisect_left
from collections import defaultdict
from math import gcd, isqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOUND = 16_384


def table(path):
    with path.open() as source:
        return list(csv.DictReader(source, delimiter="\t"))


def small_primes(limit):
    prime = bytearray([1]) * (limit + 1)
    prime[0:2] = bytes(2)
    for p in range(2, isqrt(limit) + 1):
        if prime[p]:
            for multiple in range(p * p, limit + 1, p):
                prime[multiple] = 0
    return [p for p in range(2, limit + 1) if prime[p]]


def allowed(value, base, external, smooth_square=False):
    for p in base:
        while value % p == 0:
            value //= p
    odd_external = 0
    for p in external:
        if p * p > value:
            break
        parity = 0
        while value % p == 0:
            value //= p
            parity ^= 1
        odd_external += parity
        if odd_external > 2:
            return False
    if smooth_square and value > BOUND:
        return False
    if value > 1 and isqrt(value) ** 2 != value:
        # If p*p passed the remainder, it is prime. Otherwise all its prime
        # factors exceed the bound, so any odd valuation disqualifies it.
        return value <= BOUND and odd_external < 2
    return True


def training_context():
    halves = defaultdict(list)
    for row in table(HERE / "square_tail-halves.tsv"):
        a, b, c = (int(row[key + "_hex"], 16) for key in "abc")
        halves[int(row["n_hex"], 16)].append(
            (int(row["sign"]), int(row["valid_bytes"]), 1 + int(row["q2"]), a, b, c)
        )
    bases = {}
    with gzip.open(HERE / "cofactor-low8.txt.gz", "rt") as stream:
        for line in stream:
            if line.startswith("C "):
                _, hn, k, _, *base = line.split()
                bases[int(hn, 16)] = (int(k), set(map(int, base)))
    expected = {
        int(row["n_hex"], 16): int(row["first_position"])
        for row in table(HERE / "square_tail-caps.tsv")
        if int(row["max_odd"]) == 2 and int(row["bound"]) == BOUND
    }
    assert len(expected) == 8
    return halves, bases, expected


def fresh_context():
    halves = defaultdict(list)
    bases = {}
    with gzip.open(HERE / "square_tail-stage-native.txt.gz", "rt") as stream:
        for line in stream:
            tag, *fields = line.split()
            if tag == "C":
                n = int(fields[0], 16)
                assert n not in bases
                bases[n] = (int(fields[1]), set(map(int, fields[2:])))
            elif tag == "H":
                halves[n].append(tuple(map(int, fields)))
            else:
                assert tag == "E"
    expected = {}
    supplied = table(HERE / "square_tail-stage-certificates.tsv")
    assert len(supplied) == len(bases) == 40
    for item in supplied:
        n = int(item["n_hex"], 16)
        assert len(halves[n]) == int(item["captured_halves"]) <= 12
        if item["factor_hex"] != "-":
            expected[n] = int(item["paid_positions"])
        else:
            assert int(item["nullity"]) == 0
            assert int(item["paid_positions"]) == sum(h[1] for h in halves[n])
    assert len(expected) == 38
    return halves, bases, expected


def verify(path, fresh=False):
    halves, bases, expected = fresh_context() if fresh else training_context()
    primes = small_primes(BOUND)
    seen = set()
    misses = set()
    total = 0
    for certificate in table(path):
        n = int(certificate["n_hex"], 16)
        if fresh and certificate["factor_hex"] == "-":
            assert n in bases and n not in expected and n not in misses
            assert not certificate["positions"] and int(certificate["multiplier"]) == bases[n][0]
            misses.add(n)
            continue
        assert n in expected and n not in seen and n.bit_length() == 80
        seen.add(n)
        k, base = bases[n]
        assert k == int(certificate["multiplier"])
        external = [p for p in primes if p not in base]
        ends = []
        width = 0
        for half in halves[n]:
            width += half[1]
            ends.append(width)
        offsets = [int(s) for s in certificate["positions"].split(",")]
        assert len(offsets) == len(set(offsets)) and min(offsets) >= 1
        assert max(offsets) == expected[n] <= width
        x_product, signed_norm_product = 1, 1
        unique_numerators = set()
        for position in offsets:
            i = bisect_left(ends, position)
            sign, _, d, a, b, c = halves[n][i]
            off = position - (ends[i - 1] if i else 0) - 1
            x = off if sign == 1 else -1 - off
            assert b * b - a * c == k * n
            z = x * d
            u = a * z + b
            v = a * (a * z * z + 2 * b * z + c)
            assert v != 0 and u * u - v == k * n and gcd(u, n) == 1
            assert abs(u) not in unique_numerators and allowed(abs(v), base, external, fresh)
            unique_numerators.add(abs(u))
            x_product = (x_product * u) % n
            signed_norm_product *= v
        assert signed_norm_product > 0
        y = isqrt(signed_norm_product)
        assert y * y == signed_norm_product and (x_product * x_product - y * y) % n == 0
        g = gcd(x_product - y, n)
        assert g == int(certificate["factor_hex"], 16) and 1 < g < n and n % g == 0
        total += len(offsets)
    assert seen == set(expected)
    if fresh:
        assert seen | misses == set(bases)
    print(f"Verified {len(seen)} proper factors from {total} signed polynomial positions.")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run with Python assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh", action="store_true", help="check the stricter 40-input follow-up panel")
    parser.add_argument("witnesses", type=Path, nargs="?")
    args = parser.parse_args()
    default = "square_tail-stage-witnesses.tsv" if args.fresh else "square_tail-witnesses.tsv"
    verify(args.witnesses or HERE / default, args.fresh)
