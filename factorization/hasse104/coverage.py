"""Verify the balanced-prime coefficient bound and audit the frozen CM selection."""

import csv
from collections import Counter, defaultdict
from fractions import Fraction
from math import comb, gcd, isqrt
from pathlib import Path
from statistics import median


REFERENCE = Path(__file__).resolve().parents[1] / "reference104"
# Fundamental discriminants in increasing absolute value, one model per CM field.
FIELDS = { -3: 0, -4: 1728, -7: (-15)**3, -8: 20**3, -11: (-32)**3,
           -19: (-96)**3, -43: (-960)**3, -67: (-5280)**3, -163: (-640320)**3 }


def jacobi(a, n):
    sign = 1
    a %= n
    while a:
        while a % 2 == 0:
            a //= 2
            if n % 8 in (3, 5):
                sign = -sign
        if a % 4 == n % 4 == 3:
            sign = -sign
        a, n = n % a, a
    return sign if n == 1 else 0


def curve(j):
    if j == 0:
        return 0, 1
    if j == 1728:
        return -1, 0
    return -3*j*(j-1728), -2*j*(j-1728)**2


def select(n):
    """Use only N. A nonunit discriminant can directly expose a proper factor."""
    for discriminant, j in FIELDS.items():
        a, b = curve(j)
        delta = -16*(4*a**3 + 27*b**2)
        g = gcd(discriminant * delta, n)
        if 1 < g < n:
            return None, g
        if g == 1 and jacobi(discriminant, n) == -1:
            return discriminant, None
    return None, None


def scalar_bound(p, q):
    """Worst-case success for uniform scalar shift, p supersingular, q ordinary."""
    a, b = divmod((p - 1)//2, q)
    assert a in (0, 1)
    if a == 0:
        degree = b if 2*b < q else min(b, 2*(q-b)-1)
    elif 2*b < q:
        degree = b+1
    else:
        return Fraction(0)
    return Fraction(q-degree, q)


def coefficients(f, r, q):
    power = [1]
    for _ in range(r):
        result = [0]*(len(power)+3)
        for j, coefficient in enumerate(f):
            if coefficient:
                for i, v in enumerate(power):
                    result[i+j] = (result[i+j] + coefficient*v) % q
        power = result
    return [(v * comb(2*r+i, 2*r)) % q for i, v in enumerate(power[2*r:])]


def check_small():
    def prime(n):
        return n >= 2 and all(n % k for k in range(2, isqrt(n)+1))

    checks = 0
    for q in (3, 5, 7, 11):
        for a2 in (range(q) if q == 3 else (0,)):
            for a1 in range(q):
                for a0 in range(q):
                    disc = a2*a2*a1*a1 - 4*a1**3 - 4*a2**3*a0 - 27*a0*a0 + 18*a2*a1*a0
                    if disc % q == 0:
                        continue
                    f = (a0, a1, a2, 1)
                    ordinary = coefficients(f, (q-1)//2, q)[0] != 0
                    if q == 3 and not ordinary:
                        continue
                    for p in range(3, 4*q):
                        if p == q or 4*p < q or not prime(p):
                            continue
                        h = coefficients(f, (p-1)//2, q)
                        assert any(h), (p, q, f)
                        good = sum(evaluate(h, t, q) != 0 for t in range(q))
                        assert Fraction(good, q) >= scalar_bound(p, q)
                        checks += 1
    h = coefficients((0, 2, 0, 1), 9, 5)
    assert h == [0, 4, 0, 0, 0, 1, 0, 0, 0, 0]
    assert select(269 * 509) == (None, None)
    for d, j in FIELDS.items():
        a, b = curve(j)
        assert gcd(269 * 509, d * (-16) * (4*a**3 + 27*b**2)) == 1
        assert jacobi(d, 269) == jacobi(d, 509)
    print("direct small-prime polynomial and scalar-bound checks", checks)


def evaluate(coeffs, t, q):
    result = 0
    for c in reversed(coeffs):
        result = (result*t+c) % q
    return result


def rows(name):
    with (REFERENCE/name).open() as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def coverage():
    times = defaultdict(list)
    for row in rows("replication-cases.tsv"):
        engine = "tiny" if int(row["bits"]) >= 96 else "classic"
        if row["engine"] == engine:
            times[row["n_hex"]].append(int(row["wall_ns"]))
    for j in FIELDS.values():
        a, b = curve(j)
        assert 1728*4*a**3 == j*(4*a**3+27*b*b)
    census, bands = Counter(), Counter()
    data = []
    for row in rows("replication-inputs.tsv"):
        n = int(row["n_hex"], 16)
        d, immediate = select(n)
        assert not immediate, "unexpected factor from model-discriminant gcd"
        p, q = (int(row[k], 16) for k in ("p_hex", "q_hex"))
        assert p*q == n and p != q and max(p,q) < 4*min(p,q)
        samples = times[row["n_hex"]]
        assert len(samples) == 6
        weight = median([Fraction(v) for v in samples])
        census[d] += 1
        if d is None:
            data.append((d, Fraction(0), Fraction(0), weight))
            continue
        # Only the following offline orientation/probability checks read labels.
        sp, sq = pow(d, (p-1)//2, p), pow(d, (q-1)//2, q)
        assert (sp, sq) in ((p-1, 1), (1, q-1))
        if sp == 1:
            p, q = q, p
        band = "p<2q" if p < 2*q else "2q<p<3q" if p < 3*q else "3q<p<4q"
        bands[band] += 1
        degree = (p-1)//2
        quadratic = Fraction(q*(q-1)//2 - degree//2, q*q)
        data.append((d, scalar_bound(p,q), quadratic, weight))
    total = sum(row[3] for row in data)
    print("inputs", len(data), "first discriminator", dict(census), "bands", dict(bands))
    for last in FIELDS:
        admitted = {d for d in FIELDS if abs(d) <= abs(last)}
        selected = [row for row in data if row[0] in admitted]
        print("CM prefix through", last, "inputs", len(selected),
              "fallback weight %", f"{100*float(sum(row[3] for row in selected)/total):.6f}")
    for repeats in (1, 2, 4, 8):
        result = []
        for column in (1, 2):
            # Pairwise-independent new shifts are insufficient for the product;
            # the bound assumes a fresh jointly independent draw each time.
            weighted = sum(row[3]*(1-(1-row[column])**repeats) for row in data) / total
            scaled = weighted.numerator * 10**11 // weighted.denominator
            result.append(f"{scaled//10**9}.{scaled%10**9:09}")
        print("independent draws", repeats, "lower bounds on weighted successful %", *result)


if __name__ == "__main__":
    check_small()
    coverage()
