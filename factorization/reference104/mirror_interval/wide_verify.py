"""Check the archived split witnesses using only Python's integer arithmetic."""
import argparse
import csv
import ctypes
import gzip
from collections import Counter
from math import gcd, isqrt, prod
from random import Random
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parents[1] / 'tifa104'


def table(path):
    with (gzip.open(path, 'rt') if path.suffix == '.gz' else path.open()) as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def verify(rank, witnesses, a4_library=None):
    if a4_library:
        library = ctypes.CDLL(str(a4_library.resolve()))
        a4 = library.a4pair_verdict
        a4.argtypes = [ctypes.c_uint64, ctypes.c_uint64]
        a4.restype = ctypes.c_int
    frames = {}
    for row in table(ARCHIVE/'square_tail-halves.tsv'):
        n = int(row['n_hex'], 16)
        half = (int(row['valid_bytes']), int(row['sign']), 1 + int(row['q2']),
                *(int(row[name+'_hex'], 16) for name in 'abc'))
        frames.setdefault(n, []).append(half)
    records = table(rank)
    expected = {(int(row['n_hex'], 16), row['policy']): row
                for row in records if row['factor_hex'] != '-'}
    seen, positions = set(), 0
    for row in table(witnesses):
        n, policy = int(row['n_hex'], 16), row['policy']
        key = n, policy
        assert key in expected and key not in seen
        seen.add(key)
        result = expected[key]
        slots = [int(v) for v in row['positions'].split(',')]
        assert slots == sorted(set(slots)) and slots[0] > 0
        assert slots[-1] == int(result['first_position']) <= int(result['positions'])
        width = frames[n][0][0]
        xproduct, yprod, unique = 1, 1, set()
        for slot in slots:
            h, pos = divmod(slot-1, width)
            w, sign, step, a, b, c = frames[n][h]
            assert w == width and h < int(result['halves'])
            x = pos if sign > 0 else -1-pos
            z = step*x
            u = a*z + b
            v = a * ((a*z+2*b)*z+c)
            assert abs(u) not in unique and gcd(u,n) == 1
            unique.add(abs(u))
            assert u*u-v == b*b-a*c and (u*u-v) % n == 0
            xproduct = xproduct * u % n
            yprod *= v
        assert yprod > 0
        y = isqrt(yprod)
        assert y*y == yprod
        g = gcd(xproduct-y, n)
        assert g == int(result['factor_hex'], 16) == int(row['factor_hex'], 16)
        assert 1 < g < n and n % g == 0
        if a4_library:
            for factor in (g, n // g):
                assert a4(factor >> 64, factor & (2**64-1)) in (1, 2)
        positions += len(slots)
    assert seen == set(expected)
    print(f'{len(seen)} witnessed productive ranks, {positions} signed positions')
    if a4_library:
        print(f'{2*len(seen)} successful A4 v2 factor checks')


def check_private_helper(helper):
    rng = Random(771989)
    cases = [[1], [25], [1, 1, 1], [25, 25, 225, 245, 125, 338, 49],
             [rng.randrange(1, 100000) for _ in range(1037)]]
    native = {2, 3, 11}
    for values in cases:
        factors = []
        support = Counter()
        for x in values:
            remaining, divisors = x, {}
            p = 2
            while p*p <= remaining:
                while remaining % p == 0:
                    divisors[p] = divisors.get(p, 0) + 1
                    remaining //= p
                p += 1
            if remaining > 1:
                divisors[remaining] = 1
            factors.append(divisors)
            support.update(divisors.keys())
        expected = []
        for i, fact in enumerate(factors):
            ext = {p:e for p,e in fact.items() if p not in native}
            if all(support[p] > 1 or e % 2 == 0 for p,e in ext.items()):
                odd = sorted(p for p,e in ext.items() if e%2)
                expected.append((i, prod(p**e for p,e in ext.items()), odd))
        source = f'{len(values)} {prod(native):x}\n' + ''.join(f'{v:x}\n' for v in values)
        reply = subprocess.run([helper], input=source, capture_output=True, text=True, check=True)
        found = []
        for line in reply.stdout.splitlines():
            idx, rough, *atoms = line.split()
            found.append((int(idx), int(rough,16), sorted(int(p,16) for p in atoms)))
        assert found == expected
    print(f'{sum(map(len,cases))} test norms agree with direct trial division')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rank', type=Path)
    parser.add_argument('witnesses', type=Path)
    parser.add_argument('--check-helper', type=Path)
    parser.add_argument('--a4-library', type=Path)
    args = parser.parse_args()
    if args.check_helper:
        check_private_helper(args.check_helper.resolve())
    verify(args.rank, args.witnesses, args.a4_library)
