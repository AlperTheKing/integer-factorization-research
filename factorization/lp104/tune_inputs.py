"""Generate synthetic balanced products. The benchmark proves both prime labels."""
import argparse
import random


def passes_screen(n):
    for p in (3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return False
    q = n - 1
    s = 0
    while q % 2 == 0:
        q //= 2
        s += 1
    for base in (2, 3, 5, 7, 11, 13, 17, 19, 23):
        x = pow(base, q, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x*x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def prime(rng, bits):
    while True:
        n = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        if passes_screen(n):
            return n


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('seed', nargs='*', type=int, default=[104513, 104519])
    args = ap.parse_args()
    seen = set()
    for seed in args.seed:
        rng = random.Random(seed)
        rows = []
        for bits in range(72, 105):
            for _ in range(4):
                while True:
                    p, q = sorted((prime(rng, bits//2), prime(rng, (bits+1)//2)))
                    n = p*q
                    if n.bit_length() == bits and p != q and n not in seen:
                        break
                rows.append((bits,n,p,q))
                seen.add(n)
        rng.shuffle(rows)
        for idx, (bits,n,p,q) in enumerate(rows):
            print(seed, idx, bits, format(n,'x'), format(p,'x'), format(q,'x'), sep='\t')


if __name__ == '__main__':
    main()
