"""Exact lower bounds on representation sizes and on auxiliary CM levels."""

from math import comb, isqrt
from statistics import median_low

from coverage import jacobi, rows, select


def odd_primes_through(limit):
    prime = bytearray(b"\x01") * (limit + 1)
    for m in range(2, isqrt(limit) + 1):
        if prime[m]:
            for composite in range(m*m, limit+1, m):
                prime[composite] = 0
    return [m for m in range(3, limit+1, 2) if prime[m]]


def degree_bound(discriminant, primes):
    split = 0
    for ell in primes:
        if 4 * ell**6 >= -discriminant:
            break
        split += jacobi(discriminant, ell) == 1
    return 1 + 2*split + 4*comb(split, 2) + 8*comb(split, 3)


def root_bytes_bound(n, field):
    """Lower bound for the byte length of the exact compact root, Cai Thm 1.1."""
    assert field in (-3, -4) and 4*n >= 10**15
    # log(|root|) > sqrt(4N)/60 (cube) or sqrt(4N)/5 (square).
    # Use ln(2) < 0.694 and round the square root down for a rigorous bound.
    denominator = 60 if field == -3 else 5
    return 1 + 1000 * isqrt(4*n) // (8 * 694 * denominator)


def main():
    primes = odd_primes_through(65536)
    levels, order_four, maximal = [], [], []
    root_sizes = {-3: [], -4: []}
    for row in rows("replication-inputs.tsv"):
        n = int(row["n_hex"], 16)
        d, direct = select(n)
        assert d is not None and direct is None
        p, q = (int(row[key], 16) for key in ("p_hex", "q_hex"))
        assert p*q == n and jacobi(d, p)*jacobi(d, q) == -1
        inert = p if jacobi(d,p) < 0 else q
        levels.append((inert + abs(d) - 1) // abs(d))
        order_four.append(degree_bound(-4*n, primes))
        if n % 4 == 3:
            maximal.append(degree_bound(-n, primes))
        if d in root_sizes:
            root_sizes[d].append(root_bytes_bound(n, d))
    for label, entries in [("minimum auxiliary level",levels),
                           ("degree lower bound, -4N",order_four),
                           ("degree lower bound, -N",maximal)]:
        print(label, "count/min/lower-median/max",
              len(entries), min(entries), median_low(entries), max(entries))
    for field, entries in root_sizes.items():
        print("compact root byte lower bound", field, "count/min/lower-median/max",
              len(entries), min(entries), median_low(entries), max(entries))


if __name__ == "__main__":
    main()
