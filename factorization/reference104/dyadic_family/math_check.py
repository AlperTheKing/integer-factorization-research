"""Exhaustively check small dyadic QS coefficients using Python's integer arithmetic."""
from collections import Counter
from itertools import combinations
from math import gcd, prod
from pathlib import Path
import argparse
import csv


def dyadic_branch(discriminant, exponent):
    """Return B mod 2^(e+1), B=1 mod 4 and B²=D mod 2^(e+2)."""
    b = 1
    for previous in range(1, exponent):
        lift_bit = ((b*b - discriminant) >> (previous + 2)) & 1
        b += lift_bit << (previous + 1)
    return b


def lanes(discriminant, exponent, odd_primes):
    roots = [dyadic_branch(discriminant, exponent)]
    period = 1 << (exponent + 1)
    for p in odd_primes:
        r = next(x for x in range(1, p) if x*x % p == discriminant % p)
        inv = pow(period, -1, p)
        roots = [b + period * (((signed - b) * inv) % p)
                 for b in roots for signed in (r, -r)]
        period *= p
    return period, roots


def first_common(b, s, c, t):
    """Least residue of a common progression and its period, or no intersection."""
    g = gcd(s, t)
    if (c-b) % g:
        return None
    mod = t // g
    step = ((c-b)//g * pow(s//g, -1, mod)) % mod if mod > 1 else 0
    return (b + s*step) % (s*mod), s*mod


def finite_common(left, right, sign):
    b, s, x0, x1 = left
    c, t, y0, y1 = right
    low, high = sorted((sign*(c+t*y0), sign*(c+t*y1)))
    low, high = max(b+s*x0, low), min(b+s*x1, high)
    solution = first_common(b, s, sign*c, t)
    if solution is None or low > high:
        return 0
    z, period = solution
    return (high-z)//period - (low-1-z)//period


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    output = parser.parse_args().output
    counts = Counter()
    for d in range(1, 258, 8):
        split = [p for p in (3, 5, 7, 11, 13)
                 if d % p and any(x*x % p == d % p for x in range(p))]
        subsets = [()] + [(p,) for p in split] + list(combinations(split, 2))
        by_d = []
        for mask in subsets:
            m = prod(mask)
            base = m
            b_odd = next(b for b in range(1, 2*base, 2) if (b*b-d) % (4*base) == 0)
            q_odd = lambda x: base*x*x + b_odd*x + (b_odd*b_odd-d)//(4*base)
            for j in range(1, 8):
                assert sum(q_odd(x) % (1 << j) == 0 for x in range(1 << j)) == 2
                counts['odd_base_valuation_periods'] += 1
            for e in range(1, 7):
                a = (1 << e)*m
                s, roots = lanes(d, e, mask)
                direct = {b for b in range(s) if (b*b-d) % (4*a) == 0}
                reflected = {(-r) % s for r in roots}
                assert len(roots) == len(set(roots)) == 1 << len(mask)
                assert not reflected.intersection(roots) and set(roots) | reflected == direct
                counts['complete_coefficient_root_sets'] += 1
                for b in roots:
                    c = (b*b-d)//(4*a)
                    q = lambda x: a*x*x + b*x + c
                    for x in range(-17, 18):
                        assert (s*x+b)**2-d == 4*a*q(x)
                        counts['signed_norm_identities'] += 1
                    for j in range(1, 8):
                        assert sum(q(x) % (1 << j) == 0 for x in range(1 << j)) == 1
                        counts['even_base_valuation_periods'] += 1
                    for p in mask:
                        for j in (1, 2):
                            assert sum(q(x) % p**j == 0 for x in range(p**j)) == 1
                            counts['coefficient_prime_valuation_periods'] += 1
                    t = (-c) % 2
                    b2 = b + s*t
                    c2 = (b2*b2-d)//(8*a)
                    for x in range(-5, 6):
                        assert q(2*x+t) == 2*(2*a*x*x+b2*x+c2)
                        counts['adjacent_exponent_identities'] += 1
                    bcenter = b if 2*b <= s else b-s
                    by_d.append((bcenter, s, -4, 5))
        for left, right in combinations(by_d, 2):
            lvalues = {left[0] + left[1]*i for i in range(left[2],left[3]+1)}
            rvalues = {right[0] + right[1]*i for i in range(right[2],right[3]+1)}
            for sign in (1, -1):
                expected = len(lvalues & {sign*r for r in rvalues})
                assert finite_common(left, right, sign) == expected
                counts['finite_signed_lane_intersections'] += 1
    with output.open('w') as stream:
        tab = csv.writer(stream, delimiter='\t', lineterminator='\n')
        tab.writerow(['check', 'count'])
        tab.writerows(sorted(counts.items()))


if __name__ == '__main__':
    main()
