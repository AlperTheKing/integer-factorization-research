"""Count locally equivalent mixed-sign targets for the 24 public canonical pencils."""
import argparse
import csv
from functools import cache
from math import gcd, isqrt
from pathlib import Path
import sys

from gap_audit import gap_divisors
from pencil import basis


@cache
def represents_one_mod_eight(a, b, c):
    return any((a*x*x + 2*b*x*y + c*y*y) % 8 == 1
               for x in range(8) for y in range(8))


def counts(p, q):
    """Fix B=2(p+q). Keep the order of the signed coefficients A and C."""
    delta, b = q-p, p+q
    divisors = sorted(gap_divisors(delta))  # exact trial division, all divisors of delta²
    nonsquare = primitive = at_p = at_pq = positive = negative = 0
    first = None
    for h in divisors:
        for a in (h, -h):
            if a > 0 and isqrt(a)**2 == a:
                continue
            nonsquare += 1
            c = delta**2 // a
            if gcd(a, 2*b, c) != 1:
                continue
            primitive += 1
            odd = a if a % 2 else c
            passes_two = odd % 4 == 1
            assert passes_two == represents_one_mod_eight(a % 8, b % 8, c % 8)
            if pow(a, (p-1)//2, p) != 1:
                continue
            at_p += 1
            if pow(a, (q-1)//2, q) != 1:
                continue
            at_pq += 1
            if passes_two:
                if a > 0:
                    positive += 1
                else:
                    negative += 1
                if first is None:
                    first = a
    return (len(divisors), nonsquare, primitive, at_p, at_pq,
            positive, negative, positive+negative, first if first is not None else "-")


def check_basis(n):
    m, f, g = basis(n)
    for c, b, a in (f, g):
        assert c == -m*b + (n-m*m)*a
        assert b*b-4*a*c == (b+2*m*a)**2-4*n*a*a
    assert abs(f[1]*g[2] - f[2]*g[1]) == 1


def example():
    # For N=87 the two members x²+x−3 and x²+2x−12 have discriminants 13 and 52.
    p, q = 3, 29
    n = p*q
    check_basis(n)
    v, w = (19, 1), (20, 1)
    a = v[0]**2 - 4*n*v[1]**2
    b = v[0]*w[0] - 4*n*v[1]*w[1]
    c = w[0]**2 - 4*n*w[1]**2
    assert abs(v[0]*w[1] - v[1]*w[0]) == 1
    assert (a, 2*b, c) == (13, 2*(p+q), 52) and a*c == (p-q)**2
    assert (gcd(2*b-2*(q-p), n), gcd(2*b+2*(q-p), n)) == (p, q)
    assert counts(p, q)[-1] == 13
    print("N=87  target=(13,64,52)  determinant=-1  mixed gcds=(3,29)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, nargs="?")
    parser.add_argument("--example", action="store_true")
    args = parser.parse_args()
    if args.example:
        example()
        return
    if args.manifest is None:
        parser.error("provide the public replication manifest or --example")
    with args.manifest.open() as handle:
        rows = {(int(r["seed"]), int(r["id"])): r
                for r in csv.DictReader(handle, delimiter="\t")}
    cases = [(106003, i) for i in range(12)]
    cases.extend((106019, i) for i in (*range(0, 31, 3), 32))
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow("seed id bits n divisors_abs_delta_squared nonsquare_signed primitive "
                    "passed_p passed_pq local_positive local_negative local_total first_a".split())
    for seed, i in cases:
        row = rows[seed, i]
        n, p, q = (int(row[k], 16) for k in ("n_hex", "p_hex", "q_hex"))
        assert n == p*q and 2 < p < q and n % 2 and n.bit_length() == int(row["bits"])
        check_basis(n)
        writer.writerow((seed, i, n.bit_length(), n, *counts(p, q)))


if __name__ == "__main__":
    main()
