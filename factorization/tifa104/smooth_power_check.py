"""Verify weighted smooth-part screening on actual offered rows and limb boundaries."""
import argparse
from collections import Counter
import csv
import gzip
from math import prod
from pathlib import Path
import random
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def trace(path):
    contexts = []
    with gzip.open(path, "rt") as f:
        for line in f:
            tag, *fields = line.split()
            if tag == "C":
                n, k, _, *base = fields
                n, k = int(n, 16), int(k)
                rows = []
                contexts.append((n.bit_length(), list(map(int,base)), rows))
            elif tag == "R":
                u, y, a = (int(x,16) for x in fields)
                assert u*u-k*n == a*y and y != 0
                rows.append(y)
    return contexts


def remainder(y, base):
    cofactor = abs(y)
    for p in base:
        while cofactor % p == 0:
            cofactor //= p
    return cofactor


def target_cases():
    primes = [2,3,5,7,11,13,17,31,73,131,137,139,149]
    rows = {1, -1, 2**64-1, 2**64+1, 2**127-1, 2**127+1, 2**128+1}
    for p in primes+[19,23,151,257]:
        t = 1
        while t.bit_length() <= 170:
            rows.update((t, -t, t*19, -(t*23), t << 65))
            t *= p
    rng = random.Random(69011)
    for width in (16, 48, 63, 64, 65, 100, 126, 127, 128, 129, 180):
        rows.update(rng.getrandbits(width) or 1 for _ in range(100))
    rows = sorted(rows)
    rng.shuffle(rows)
    return (0,primes,rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('oracle', type=Path)
    args = parser.parse_args()
    assets = trace(HERE/'cofactor-low8.txt.gz')
    data = []
    metrics = {}
    for width, base, rows in [*assets, target_cases()]:
        counts = metrics.setdefault(width, Counter())
        counts['contexts'] += 1
        data.extend((f"{len(base)} {len(rows)}", " ".join(map(str, base))))
        z, weighted = prod(base), 1
        for p in base:
            maximum, power = 0, 1
            while power*p < 2**64:
                maximum, power = maximum+1, power*p
            exponent = 1 if p == 2 else max(1,(maximum+7)//8)
            weighted *= p**exponent
        counts['native_limbs'] += (z.bit_length()+63)//64
        counts['weighted_limbs'] += (weighted.bit_length()+63)//64
        for y in rows:
            expected = remainder(y,base)
            odd = abs(y) // (abs(y)&-abs(y))
            counts['one_limb'] += odd < 2**64
            counts['rows'] += 1
            counts['smooth'] += expected == 1
            data.append(f'{y} {expected}')
    subprocess.run([args.oracle.resolve()],input='\n'.join(data)+'\n',text=True,check=True)
    out = csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    names = 'contexts rows one_limb smooth native_limbs weighted_limbs'.split()
    out.writerow(['width',*names])
    for width, counts in sorted(metrics.items()):
        out.writerow([width,*[counts[k] for k in names]])


if __name__ == '__main__':
    main()
