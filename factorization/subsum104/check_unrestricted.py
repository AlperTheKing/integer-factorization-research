"""Compare the 2-primary character oracle with every subset of small signed relations."""
from itertools import combinations
from math import gcd, isqrt, prod
from random import Random
from unrestricted_oracle import classify


def decompose(v):
    pairs = []
    p = 2
    while p*p <= v:
        e = 0
        while v % p == 0:
            e += 1
            v //= p
        if e:
            pairs.append((p,e))
        p = p+1 if p == 2 else p+2
    if v != 1:
        pairs.append((v,1))
    return tuple(pairs)


def main():
    rng = Random(104383)
    subsets = count = 0
    for p,q in [(3,5),(3,7),(5,7),(7,11),(13,17),(17,41),(3,65537)]:
        n = p*q
        for i in range(20):
            values = rng.sample(range(1, min(4*n,500)), 7)
            if i % 2 == 0:
                values += [n]
            if i % 3 == 0:
                values += [p]
            rows = {y: (int(y*y < n),decompose(abs(y*y-n))) for y in values}
            # Integer products and ordinary square roots, independently of field logs.
            good = any(1 < gcd(y,n) < n for y in rows)
            dependencies = 0
            for size in range(len(rows)+1):
                for ys in combinations(rows,size):
                    subsets += 1
                    f = prod(y*y-n for y in ys)
                    if f < 0:
                        continue
                    r = isqrt(f)
                    if r*r != f:
                        continue
                    dependencies += 1
                    l = prod(ys)
                    good |= 1 < gcd(l-r,n) < n or 1 < gcd(l+r,n) < n
            dim, split = classify(n,p,q,rows)
            if 1 << dim != dependencies or split != good:
                raise ArithmeticError((n, rows, dim, split, dependencies, good))
            count += 1
    print(f"Exact square roots and both gcds agree on {subsets} subsets from {count} signed relation sets.")


if __name__ == "__main__":
    main()
