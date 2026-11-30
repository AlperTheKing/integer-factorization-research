"""Exact denominator/offset minima for one splitting linear row on labelled toy data."""
import argparse
import csv
from math import gcd, isqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
PANEL = HERE.parent / "tifa104/joint_holdout-inputs.tsv"


def check(p, q, v, x, y):
    n = p*q
    assert x*x == n*v + y*y and v > 0 and y > 0 and gcd(y, n*v) == 1
    assert {gcd(x-y, n), gcd(x+y, n)} == {p,q}


def least_denominator(p, q, bound_d):
    n = p*q
    # 1 mod p and -1 mod q. Its negative gives the reverse pair of local signs.
    r = (1 + p*((-2 * pow(p, -1, q)) % q)) % n
    best = None
    for y in range(1, isqrt(bound_d)+1):
        if gcd(y, n) != 1:
            continue
        for sign in (-1, 1):
            x = (sign * r * y) % n
            if x <= y:
                x += n*((y-x)//n + 1)
            # x advances through every residue modulo y, so this loop terminates.
            while gcd(x, y) != 1:
                x += n
            v = (x*x - y*y)//n
            check(p, q, v, x, y)
            point = (v, y, x)
            if best is None or point < best:
                best = point
    return best


def least_difference(p, q, max_v):
    best = None
    for a in range(1, max_v+1):
        for b in range(1, max_v//a+1):
            left, right = p*a, q*b
            if (left-right) % 2 != 0 or left == right:
                continue
            y = abs(left-right)//2
            v = a*b
            if gcd(y, p*q*v) != 1:
                continue
            x = (left+right)//2
            check(p, q, v, x, y)
            point = (y*y, v, x)
            if best is None or point < best:
                best = point
    return best


def verify_toy():
    # Independent enumeration of x, not CRT roots or assignments of p and q.
    for p,q in ((11,17),(17,23),(29,47),(13,37),(19,31)):
        n = p*q
        for bound_d, max_v in ((4,4),(16,16),(64,64)):
            min_v = least_denominator(p,q,bound_d)[0]
            min_d = least_difference(p,q,max_v)[0]
            # The formula furnishes finite witness bounds. Brute force checks
            # every possible smaller solution and the cited witness itself.
            def splits(x,y):
                return gcd(x,y) == 1 and gcd(y,n) == 1 and 1 < gcd(x-y,n) < n
            vs = []
            for y in range(1,isqrt(bound_d)+1):
                for x in range(y+1,isqrt(n*min_v+y*y)+1):
                    v, rem = divmod(x*x-y*y,n)
                    if rem==0 and v>0 and splits(x,y):
                        vs.append(v)
            ds = []
            for v in range(1,max_v+1):
                for y in range(1,isqrt(min_d)+1):
                    s = n*v+y*y
                    x = isqrt(s)
                    if x*x==s and splits(x,y):
                        ds.append(y*y)
            assert min(vs)==min_v and min(ds)==min_d


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    verify_toy()
    with PANEL.open() as source, args.output.open("x") as target:
        writer = csv.writer(target, delimiter="\t", lineterminator="\n")
        writer.writerow("n_hex bits radius cap_v least_v_at_radius witness_y witness_x least_d_at_cap witness_v witness_x_at_cap".split())
        for row in csv.DictReader(source,delimiter="\t"):
            p, q, n = (int(row[k],16) for k in ("p_hex","q_hex","n_hex"))
            assert n == p*q and 1 < p < q
            for cap_v, radius in ((4,4096),(64,32768)):
                v, y, x = least_denominator(p,q,radius)
                d, vv, xx = least_difference(p,q,cap_v)
                assert (v <= cap_v) == (d <= radius)
                writer.writerow([row["n_hex"],row["bits"],radius,cap_v,v,y,x,d,vv,xx])


if __name__ == "__main__":
    main()
