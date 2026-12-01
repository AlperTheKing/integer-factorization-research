"""Find the first productive square dependency in three nested row spaces."""
import csv
import ctypes as ct
import gzip
import os
import sys
from math import gcd, isqrt, prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43}
SCALE = [0] + [max(d for d in range(1, isqrt(i) + 1) if i % (d * d) == 0)
               for i in range(1, 513)]


class Factors(ct.Structure):
    _fields_ = [("count", ct.c_int), ("exponents", ct.c_int * 15),
                ("primes", ct.c_ulong * 15)]


def factor_function():
    path = os.environ.get("FLINT_LIB", "/tmp/asal-flint-dev/prefix/lib/libflint.dylib")
    factor = ct.CDLL(path).n_factor
    factor.argtypes = (ct.POINTER(Factors), ct.c_ulong, ct.c_int)
    factor.restype = None
    return factor


class Dependencies:
    def __init__(self):
        self.columns = {}
        self.pivots = {}
        self.first = 0
        self.nullity = 0

    def insert(self, labels, index):
        parity = 0
        for label in labels:
            position = self.columns.setdefault(label, len(self.columns))
            parity ^= 1 << position
        subset = 1 << index
        while parity:
            pivot = parity.bit_length() - 1
            if pivot not in self.pivots:
                self.pivots[pivot] = (parity, subset)
                return 0
            earlier, members = self.pivots[pivot]
            parity ^= earlier
            subset ^= members
        self.nullity += 1
        return subset


def splits(n, subset, rows):
    x, radicand = 1, 1
    while subset:
        bit = subset & -subset
        a, residual = rows[bit.bit_length() - 1]
        x = x * a % n
        radicand *= residual
        subset ^= bit
    y = isqrt(radicand)
    assert y * y == radicand
    return any(1 < gcd(n, x + sign * y) < n for sign in (-1, 1))


def audit(n, factor):
    spaces = {name: Dependencies() for name in ("equal", "characters", "all")}
    nonsquares = Dependencies()
    directions = set()
    repeated = 0
    all_repeats = 0
    rows = []
    for i in range(1, 513):
        target = 480 * i * n
        a = 1 + isqrt(target - 1)
        residual = a * a - target
        assert residual and gcd(a, n) == 1
        rows.append((a, residual))
        divisor = gcd(a, SCALE[i])
        all_repeats += divisor > 1
        f = Factors()
        factor(ct.byref(f), residual, 1)
        powers = [(f.primes[j], f.exponents[j]) for j in range(f.count)]
        assert prod(p ** e for p, e in powers) == residual
        odd = [p for p, e in powers if e % 2]
        if odd:
            scale = gcd(a * a, i)
            direction = (a * a // scale, i // scale)
            assert (divisor > 1) == (direction in directions)
            if divisor > 1:
                square = divisor * divisor
                assert rows[i // square - 1] == (a // divisor, residual // square)
            if direction in directions:
                repeated += 1
            directions.add(direction)
            subset = nonsquares.insert(odd, i - 1)
            if subset and not nonsquares.first and splits(n, subset, rows):
                nonsquares.first = i
        small = [p for p in odd if p in BASE]
        outside = prod(p for p in odd if p not in BASE)
        opaque = prod(p ** e for p, e in powers if p not in BASE)
        label_sets = {
            "equal": small + ([-opaque] if outside != 1 else []),
            "characters": small + ([-outside] if outside != 1 else []),
            "all": odd,
        }
        for name, space in spaces.items():
            if space.first:
                continue
            subset = space.insert(label_sets[name], i - 1)
            if subset and splits(n, subset, rows):
                space.first = i
    assert nonsquares.nullity >= repeated
    return {name: space.first for name, space in spaces.items()}, nonsquares, repeated, all_repeats


def main():
    factor = factor_function()
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(("panel", "bits", "n", "hart", "equal", "characters", "all",
                     "nonsquare_first", "nonsquare_nullity", "proportional_duplicates",
                     "all_row_duplicates"))
    for panel in ("primary", "confirmation"):
        with gzip.open(HERE / f"{panel}_times.tsv.gz", "rt") as handle:
            measured = {(int(r["n"]), r["arm"]): int(r["index"]) if
                        r["stage"] in ("square", "relation") else 0
                        for r in csv.DictReader(handle, delimiter="\t") if r["pass"] == "0"}
        with (HERE / f"{panel}.tsv").open() as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                n = int(row["n"])
                first, nonsquares, repeated, all_repeats = audit(n, factor)
                for arm in ("equal", "characters"):
                    assert first[arm] == measured[n, arm], (n, arm, first[arm], measured[n, arm])
                cutoffs = [measured[n, "hart"], *first.values()]
                assert all((a or 513) >= (b or 513) for a, b in zip(cutoffs, cutoffs[1:]))
                assert (first["all"] or 513) == min(cutoffs[0] or 513, nonsquares.first or 513)
                writer.writerow((panel, row["bits"], n, *cutoffs, nonsquares.first,
                                 nonsquares.nullity, repeated, all_repeats))


if __name__ == "__main__":
    main()
