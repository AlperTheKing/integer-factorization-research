"""Exact square recovery for two irreducible quadratics with common root m mod n.

A row (a,b) represents a-b*alpha in either field. Polynomial coefficients
are supplied as (A,B,C) in descending order. This is an arithmetic audit.
"""
import csv
from fractions import Fraction
from functools import lru_cache
from math import gcd, isqrt, prod
from pathlib import Path
import sys


def square_in_q(x):
    x = Fraction(x)
    if x < 0:
        return None
    a, b = isqrt(x.numerator), isqrt(x.denominator)
    if a * a == x.numerator and b * b == x.denominator:
        return Fraction(a, b)
    return None


def field_product(left, right, discriminant):
    a, b = left
    c, d = right
    return a * c + discriminant * b * d, a * d + b * c


def field_root(x, y, discriminant):
    """Return rational (u,v) with (u+v*sqrt(D))^2=x+y*sqrt(D), or None."""
    if discriminant == 0 or square_in_q(discriminant) is not None:
        raise ValueError("the discriminant must define a quadratic field")
    if y == 0:
        root = square_in_q(x)
        if root is not None:
            return root, Fraction(0)
        root = square_in_q(Fraction(x) / discriminant)
        return (Fraction(0), root) if root is not None else None
    norm_root = square_in_q(x * x - discriminant * y * y)
    if norm_root is None:
        return None
    for sign in (1, -1):
        u = square_in_q((x + sign * norm_root) / 2)
        if u:
            candidate = u, Fraction(y) / (2 * u)
            if field_product(candidate, candidate, discriminant) == (x, y):
                return candidate
    return None


def root_for_product(polynomial, rows):
    A, B, C = polynomial
    if not A:
        raise ValueError("expected quadratic polynomial")
    discriminant = B * B - 4 * A * C
    value = (1, 0)
    scale = 1
    for a, b in rows:
        # (2A)^2(a-b*alpha) lies in Z[sqrt(D)].
        entry = 2 * A * (2 * A * a + B * b), -2 * A * b
        value = field_product(value, entry, discriminant)
        scale *= 2 * A
    root = field_root(*value, discriminant)
    if root is None:
        return None
    assert field_product(root, root, discriminant) == value
    return root[0] / scale, root[1] / scale


def root_residue(n, m, polynomial, rows):
    A, B, C = polynomial
    if (A * m * m + B * m + C) % n:
        raise ValueError("supplied modular root is not common")
    if gcd(2 * A, n) != 1:
        raise ValueError(f"nonunit polynomial denominator, gcd={gcd(2 * A, n)}")
    root = root_for_product(polynomial, rows)
    if root is None:
        return None
    for coefficient in root:
        d = gcd(coefficient.denominator, n)
        if d != 1:
            raise ValueError(f"nonunit root denominator, gcd={d}")
    numerator = root[0] + root[1] * (2 * A * m + B)
    residue = numerator.numerator * pow(numerator.denominator, -1, n) % n
    value = prod(a - b * m for a, b in rows) % n
    if residue * residue % n != value:
        raise ArithmeticError("modular square mismatch")
    return root, residue


def factor_from_rows(n, m, polynomials, rows):
    """Require exact squares on both sides; report field roots, residues, and gcds."""
    if len(polynomials) != 2 or not rows or n < 3 or n % 2 == 0:
        raise ValueError("expected an odd modulus, two quadratics and a nonempty relation")
    outcomes = [root_residue(n, m, poly, rows) for poly in polynomials]
    if None in outcomes:
        return None
    roots, residues = zip(*outcomes)
    x, y = residues
    return roots, residues, (gcd(x - y, n), gcd(x + y, n))


def factor_from_edges(n, m, fields, edges):
    """Each edge (i,j,a,b) contributes its element to both endpoint fields."""
    if not edges or n < 3 or n % 2 == 0:
        raise ValueError("expected an odd modulus and a nonempty dependency")
    incident = {}
    y = 1
    for i, j, a, b in edges:
        if i == j:
            raise ValueError("edge endpoints must be distinct")
        incident.setdefault(i, []).append((a, b))
        incident.setdefault(j, []).append((a, b))
        y = y * (a - b * m) % n
    roots = {}
    x = 1
    for key, rows in incident.items():
        result = root_residue(n, m, fields[key], rows)
        if result is None:
            return None
        roots[key] = result
        x = x * result[1] % n
    if (x * x - y * y) % n:
        raise ArithmeticError("edge square mismatch")
    return roots, (x, y), (gcd(x - y, n), gcd(x + y, n))


def check_examples():
    n, m = 79223, 24596
    f, g = (10, 3, 1), (3, -2, 28)
    two = factor_from_rows(n, m, (f, g), ((3, 1), (-9, 1)))
    assert two[1:] == ((71212, 49193), (227, 349))
    assert two[0] == ((Fraction(3, 20), Fraction(19, 20)),
                      (Fraction(5, 3), Fraction(1, 3)))
    fields = {"G": g, "H": (4, 7, -55), "L": (7, 5, -27)}
    edges = (("G", "L", -12, 13), ("G", "H", 2, 1), ("H", "L", -27, 13))
    triangle = factor_from_edges(n, m, fields, edges)
    assert triangle[1:] == ((53720, 375), (227, 349))
    for mask in range(1, 7):
        subset = [edge for i, edge in enumerate(edges) if mask >> i & 1]
        assert factor_from_edges(n, m, fields, subset) is None
    assert field_root(2, 1, 3) is None  # totally positive nonsquare unit
    assert field_root(-31, 0, -31) == (0, 1)
    assert field_root(1, 0, -31) == (1, 0)
    assert field_root(0, 0, -31) == (0, 0)
    # Includes nonmaximal orders and denominators outside the chosen basis.
    for d in (-332, -31, 3, 12, 45, 929):
        for u in range(-5, 6):
            for v in range(-5, 6):
                root = Fraction(u, 6), Fraction(v, 10)
                value = field_product(root, root, d)
                found = field_root(*value, d)
                assert found and field_product(found, found, d) == value
    print("two-field N=79223 gcds=227,349; triangle N=79223 gcds=227,349")


def set_bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def character_kernel(n, m, fields, edges, basis, sweeps=24):
    """Filter a supplied basis in edge coordinates; certify the surviving squares."""
    by_side = {side: [] for side in fields}
    for idx, (left, right, a, b) in enumerate(edges):
        if gcd(a - b * m, n) != 1:
            raise ValueError("edge is not a unit at the test modulus")
        for side in (left, right):
            by_side[side].append((idx, a, b))
    constraints = []
    basis = list(basis)
    p = 4099
    for sweep in range(sweeps + 1):
        certificates = []
        for vector in basis:
            subset = [edges[j] for j in set_bits(vector)]
            record = factor_from_edges(n, m, fields, subset)
            if record is None:
                break
            certificates.append(record)
        else:
            return basis, constraints, certificates
        if sweep == sweeps:
            break
        # p=3 mod 4 allows deterministic modular square roots. Only nonzero
        # character evaluations of all edge generators are admitted.
        while any(p % q == 0 for q in range(3, isqrt(p) + 1, 2)):
            p += 4
        for side, (A, B, C) in fields.items():
            disc = B * B - 4 * A * C
            if (A * disc) % p == 0:
                continue
            s = pow(disc, (p + 1) // 4, p)
            if (s * s - disc) % p:
                continue
            for r in {(-B + s) * pow(2 * A, -1, p) % p,
                      (-B - s) * pow(2 * A, -1, p) % p}:
                values = [(idx, (a - b * r) % p) for idx, a, b in by_side[side]]
                if any(x == 0 for _, x in values):
                    continue
                mask = sum(1 << j for j, x in values if pow(x, (p - 1) // 2, p) == p - 1)
                hits = [bool((entry & mask).bit_count() % 2) for entry in basis]
                if any(hits):
                    j = hits.index(True)
                    pivot = basis[j]
                    basis = [v ^ pivot if hit else v for i, (v, hit) in
                             enumerate(zip(basis, hits)) if i != j]
                    constraints.append((side, p, r))
        p += 4
    return basis, constraints, None


def verify_star(field_path, case=0, stride=1, a_max=32, b_max=24):
    """Transpose the unrestricted norm-parity matrix and strip singleton columns."""
    with field_path.open() as handle:
        data = [row for row in csv.DictReader(handle, delimiter="\t")
                if int(row["case"]) == case and int(row["stride"]) == stride]
    labels = ["g"] + [f"t{j}" for j in range(-3, 4)]
    fields = {row["side"]: tuple(int(row[c]) for c in "ABC") for row in data if row["status"] == "ok"}
    if set(labels) != set(fields):
        raise ValueError("expected all eight irreducible fields")
    points = [(a, b) for b in range(1, b_max + 1)
              for a in range(-a_max, a_max + 1) if gcd(a, b) == 1]
    values = {side: [A * a * a + B * a * b + C * b * b for a, b in points]
              for side, (A, B, C) in fields.items()}
    top = max(abs(v) for sequence in values.values() for v in sequence)
    top = max(top, *(abs(poly[0]) for poly in fields.values()))
    sieve = bytearray([1]) * (isqrt(top) + 1)
    for p in range(2, isqrt(len(sieve)) + 1):
        if sieve[p]:
            sieve[p*p::p] = bytes(len(sieve[p*p::p]))
    primes = [p for p in range(2, len(sieve)) if sieve[p]]

    @lru_cache(maxsize=None)
    def odd_valuations(v):
        sign = [-1] if v < 0 else []
        v = abs(v)
        for p in primes:
            if p * p > v:
                break
            odd = False
            while v % p == 0:
                v //= p
                odd = not odd
            if odd:
                sign.append(p)
        if v > 1:
            sign.append(v)
        return frozenset(sign)

    cols = {}
    for side, sequence in values.items():
        base = odd_valuations(fields[side][0])
        label = labels.index(side)
        for pos, value in enumerate(sequence):
            # The anchor occurs on seven edges at a point. Every leaf labels one.
            edges = (127 if label == 0 else 1 << (label - 1)) << (7 * pos)
            for p in base ^ odd_valuations(value):
                key = side, p
                cols[key] = cols.get(key, 0) | edges
    masks = list(cols.values())
    peeled = 0
    survivor_mask = (1 << (7 * len(points))) - 1
    while True:
        singles = {col for col in masks if col and not (col & (col - 1))}
        if not singles:
            break
        gone = sum(singles)
        peeled += len(singles)
        survivor_mask ^= gone
        masks = [col & ~gone for col in masks if col & ~gone]
    pivots = {}
    for mask in masks:
        while mask:
            j = mask.bit_length() - 1
            if j not in pivots:
                pivots[j] = mask
                break
            mask ^= pivots[j]
    print(f"case={case} stride={stride} box={a_max}x{b_max} points={len(points)} "
          f"edges={7*len(points)} columns={len(cols)} "
          f"singleton_pivots={peeled} remaining_rank={len(pivots)} rank={peeled+len(pivots)}")
    if survivor_mask.bit_count() != len(pivots):
        basis = []
        for j in set_bits(survivor_mask):
            if j in pivots:
                continue
            mask = 1 << j
            for i, row in sorted(pivots.items()):
                if (row & mask).bit_count() % 2:
                    mask |= 1 << i
            assert all((row & mask).bit_count() % 2 == 0 for row in masks)
            basis.append(mask)
        edges = [("g", side, a, b) for a, b in points for side in labels[1:]]
        n, m = int(data[0]["n"]), int(data[0]["m"])
        kernel, constraints, certificates = character_kernel(n, m, fields, edges, basis)
        print(f"norm_nullity={len(basis)} auxiliary_constraints={len(constraints)} "
              f"remaining_dimension={len(kernel)} field_certified={certificates is not None}")
        if certificates is not None:
            for vector, record in zip(kernel, certificates):
                print(f"edges={','.join(str(i) for i in set_bits(vector))} "
                      f"residues={record[1]} gcds={record[2]}")
    return peeled + len(pivots)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        check_examples()
    else:
        verify_star(Path(sys.argv[1]), *(int(v) for v in sys.argv[2:]))
