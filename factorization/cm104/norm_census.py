"""Check the degree-two CM collision implication on prime factors from the held-out probe."""
import argparse
import csv
from collections import Counter
from math import prod

from check_minus2 import M, OFFSETS, abscissa, add, mul, psi


def reached_primes(path):
    primes = set()
    with open(path) as stream:
        rows = csv.DictReader((line for line in stream if not line.startswith("#")), delimiter="\t")
        seen = set()
        for row in rows:
            if row["method_id"] != "13":  # The same first residual is shared by the ten paths.
                continue
            identity = int(row["input_id"])
            if identity in seen:
                raise ValueError("duplicate input")
            seen.add(identity)
            factors = [term.split("^") for term in row["prime_factors_hex_pow_decimal"].split(",")]
            factors = [(int(p, 16), int(e)) for p, e in factors]
            if prod(p**e for p, e in factors) != int(row["n_hex"], 16):
                raise ValueError("incorrect factorization")
            residual = int(row["attempted_hex"], 16)
            large = [(p, e) for p, e in factors if p > 65521]
            rough = prod(p**e for p, e in large)
            expected = rough if rough.bit_length() > 64 and sum(e for _, e in large) > 1 else 0
            if residual != expected:
                raise ValueError("incorrect initial residual")
            if residual:
                primes.update(p for p, _ in large)
    if seen != set(range(len(seen))) or not primes:
        raise ValueError("missing input IDs or eligible primes")
    return primes


def audit_prime(p, seed):
    counts = Counter(primes=1)
    twist = seed**3 + 8*seed**2 + 8*seed
    a, b = 8*twist % p, 8*twist**2 % p
    base = (seed*twist % p, twist**2 % p)
    q = mul(M, base, p, a, b)
    stride = mul(30, q, p, a, b)
    if abscissa(q) in (None, 0) or abscissa(stride) in (None, 0):
        counts["exceptional"] += 1
        return counts
    babies = []
    for j in OFFSETS:
        x = abscissa(mul(j, q, p, a, b))
        squared = mul(j*j, q, p, a, b)
        babies.append((j, x, psi(x, p, a, b), abscissa(squared), abscissa(add(squared, squared, p, a, b))))
    giant = add(stride, stride, p, a, b)
    square_giant, step, acceleration = (mul(t, q, p, a, b) for t in (3600, 4500, 1800))
    for k in range(2, 52):
        u = 30*k
        gx, sx = abscissa(giant), abscissa(square_giant)
        for j, x, image, ordinary_square, weighted_square in babies:
            # Both endpoints of the original pair and its image are finite.
            # Squared indices can give O; two projective infinities compare equal.
            if gx is None or x is None or image is None:
                continue
            counts["pairs"] += 1
            ordinary, mapped = gx == x, gx == image
            square, weighted = sx == ordinary_square, sx == weighted_square
            if ordinary and not square or mapped and not weighted:
                raise ArithmeticError(f"lost ordinary or mapped pair at p={p}, x0={seed}, u={u}, j={j}")
            if mapped and mul(u*u + 2*j*j, q, p, a, b) is not None:
                raise ArithmeticError("norm failed to annihilate the point")
            counts["ordinary"] += ordinary
            counts["mapped"] += mapped
            counts["mapped_only"] += mapped and not ordinary
            counts["weighted"] += weighted
            counts["weighted_extra"] += weighted and not mapped
            counts["weighted_extra_finite"] += weighted and not mapped and sx is not None
        giant = add(giant, stride, p, a, b)
        square_giant = add(square_giant, step, p, a, b)
        step = add(step, acceleration, p, a, b)
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("probe")
    args = parser.parse_args()
    primes = reached_primes(args.probe)
    fields = "primes exceptional pairs ordinary mapped mapped_only weighted weighted_extra weighted_extra_finite".split()
    print("# Independently recomputed affine events, each distinct eligible residual prime weighted once.")
    print("# Finite original pairs only, with nonexceptional Q and 30Q. Squared endpoints are projective.")
    print("x0", *fields, sep="\t")
    for seed in (2, 3):
        totals = Counter()
        for p in sorted(primes):
            totals.update(audit_prime(p, seed))
        print(seed, *(totals[field] for field in fields), sep="\t")


if __name__ == "__main__":
    main()
