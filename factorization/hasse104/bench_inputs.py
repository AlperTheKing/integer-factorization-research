"""Generate the frozen small class-value panel, writing n,j,p,q in decimal."""
from math import isqrt
from random import Random

from coverage import FIELDS, select


def inputs():
    seen = set()
    for seed in (270197, 270211):
        rng = Random(seed)
        for width in (12, 14, 18, 20):
            half = width // 2
            primes = [
                n for n in range(1 << (half-1), 1 << half)
                if all(n % d for d in range(2, isqrt(n)+1))
            ]
            for zero in (True, False):
                for _ in range(10000):
                    p, q = sorted(rng.sample(primes, 2))
                    n = p*q
                    if n.bit_length() != width or n in seen:
                        continue
                    d, direct = select(n)
                    if d is None or direct is not None or (FIELDS[d] == 0) != zero:
                        continue
                    seen.add(n)
                    yield n, FIELDS[d], p, q
                    break
                else:
                    raise ValueError((seed, width, zero))


if __name__ == "__main__":
    print("n", "j", "p", "q", sep="\t")
    for row in inputs():
        print(*row, sep="\t")
