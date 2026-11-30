"""Certify mixed-sign coincidences across every integer translate at bounded gaps."""
import argparse
import csv
import sys
from math import gcd, isqrt
from pathlib import Path

from pencil import basis


def discriminant(f):
    c, b, a = f
    return b*b - 4*a*c


def mixed(f, g):
    c, b, a = f
    w, v, u = g
    return 2*b*v - 4*(a*w + u*c)


def gap_divisors(h):
    """Positive divisors of h², shared by all input-specific pencil scans."""
    counts = {}
    d = 2
    while d*d <= h:
        while h % d == 0:
            counts[d] = counts.get(d, 0) + 2
            h //= d
        d = 3 if d == 2 else d + 2
    if h > 1:
        counts[h] = counts.get(h, 0) + 2
    result = [1]
    for p, e in counts.items():
        result = [v*p**k for v in result for k in range(e+1)]
    return result


def direct(n, f, g, s, t):
    fs = tuple(x+s*y for x, y in zip(f, g))
    ft = tuple(x+t*y for x, y in zip(f, g))
    ds, dt = discriminant(fs), discriminant(ft)
    if not fs[2] or not ft[2] or ds*dt <= 0:
        return None
    if any(v > 0 and isqrt(v)**2 == v for v in (ds, dt)):
        return None
    y = isqrt(ds*dt)
    if y*y != ds*dt:
        return None
    j = mixed(fs, ft)
    d1, d2 = gcd(j-2*y, n), gcd(j+2*y, n)
    if 1 < d1 < n and 1 < d2 < n:
        return min(d1, d2), max(d1, d2)
    return None


def scan(p, q, f, g, divisors_by_gap):
    n = p*q
    d0, dg, j = discriminant(f), discriminant(g), mixed(f, g)
    sixteen_r = j*j - 4*d0*dg
    if dg == 0 or abs(sixteen_r) != 16*n or p == q or n % 2 == 0:
        raise ValueError("requires two distinct odd primes and absolute base resultant N")
    sign_r = 1 if sixteen_r > 0 else -1
    checks = squares = 0
    found = set()
    for h, divisors in enumerate(divisors_by_gap, 1):
        if gcd(h, n) != 1:
            continue  # The mixed-sign theorem assumes a unit gap.
        constant = sixteen_r + (dg*h)**2
        for a in divisors:
            # H±2Y are multiples of four. Their quotients have product R h².
            term = 4*dg*(p*a + sign_r*q*(h*h//a))
            for radicand in (constant-term, constant+term):
                checks += 1
                if radicand < 0:
                    continue
                root = isqrt(radicand)
                if root*root != radicand:
                    continue
                squares += 1
                for z in {root, -root}:
                    u, rem = divmod(z-j, dg)
                    if rem or (u-h) % 2:
                        continue
                    s, t = (u+h)//2, (u-h)//2
                    if direct(n, f, g, s, t):
                        found.add((h, t, s))
    return checks, squares, sorted(found)


def example():
    toys = (
        (11, 13, (1, 4, 1), (-5, -4, 2), (1, 0, 1), -143),
        (5, 17, (-4, -6, 3), (1, 0, 1), (8, -14, -6), 85),
    )
    divisors = [gap_divisors(h) for h in range(1, 21)]
    for h, divs in enumerate(divisors, 1):
        assert sorted(divs) == [d for d in range(1, h*h+1) if h*h % d == 0]
    for p, q, f, g, witness, resultant in toys:
        n = p*q
        assert mixed(f,g)**2-4*discriminant(f)*discriminant(g) == 16*resultant
        _, _, hits = scan(p, q, f, g, divisors)
        assert witness in hits
        assert hits == scan(q, p, f, g, divisors)[2]
        comparison = {(h, t, t+h) for h in range(1, 21) if gcd(h, n) == 1
                      for t in range(-500, 501) if direct(n, f, g, t+h, t)}
        assert comparison == {hit for hit in hits if -500 <= hit[1] <= 500}
        h,t,s = witness
        print(f"R={resultant} h={h} t={t} s={s} factors={direct(n, f, g, s, t)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest", nargs="?", type=Path)
    ap.add_argument("--example", action="store_true")
    ap.add_argument("--max-gap", type=int, default=4096)
    args = ap.parse_args()
    if args.example:
        example()
        return
    if not args.manifest or args.max_gap < 1:
        ap.error("provide a manifest and positive maximum gap")
    with args.manifest.open() as handle:
        data = list(csv.DictReader(handle, delimiter="\t"))
    first = [r for r in data if r["seed"] == "106003"][:12]
    widths = (72, 75, 78, 81, 84, 87, 90, 93, 96, 99, 102, 104)
    second = [min((r for r in data if r["seed"]=="106019" and int(r["bits"])==b),
                  key=lambda r: int(r["id"])) for b in widths]
    chosen = first + second
    assert len({r["n_hex"] for r in chosen}) == 24
    divisors = [gap_divisors(h) for h in range(1, args.max_gap+1)]
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow("seed id bits n max_gap square_tests square_results mixed_pairs first_gap first_t first_s".split())
    for row in chosen:
        n, p, q = (int(row[x], 16) for x in ("n_hex", "p_hex", "q_hex"))
        assert n == p*q and args.max_gap < min(p,q)
        _, f, g = basis(n)
        tests, squares, hits = scan(p, q, f, g, divisors)
        writer.writerow((row["seed"], row["id"], row["bits"], n, args.max_gap,
                         tests, squares, len(hits), *(hits[0] if hits else ("-", "-", "-"))))
        sys.stdout.flush()


if __name__ == "__main__":
    main()
