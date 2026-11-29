"""Find minimum painted positions over all prefixes of any two recorded MPQS families."""
import argparse
import csv
import itertools
import sys
from dataclasses import dataclass
from math import gcd, isqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "allrelations104"))
from prefix_verify import signature, small_factors
from replay import peel, split_native, trace


@dataclass
class Polynomial:
    length: int
    rows: list


@dataclass
class Row:
    vector: int
    y: int
    rhs: int
    index: int


def read_trace(path):
    # Public helper for the native-budget enumeration.
    for header, polys, _ in trace(path, 0, False):
        yield tuple(map(str, header)), [
            (g.length, g.disp, g.a, g.b, g.k, g.base, [(i, rem) for i, rem, _ in g.raw])
            for g in polys
        ]


def encode_row(y, rhs, index, factors, cp, cq, columns):
    negative = rhs < 0
    vector = cp(y, negative, factors) ^ cq(y, negative, factors)
    if negative:
        vector |= 2
    for ell, e in factors:
        if e % 2:
            vector ^= 1 << columns.setdefault(ell, len(columns)+1)
    return Row(vector, y, rhs, index)


def encode(n, p, q, families):
    if p*q != n or p >= q:
        raise ValueError("incorrect synthetic labels")
    cp, cq = signature(p), signature(q)
    columns = {-1: 1}
    result = []
    for family in families:
        prepared = []
        for length, disp, a, b, k, base, raw in family:
            rows = []
            for index, rem in raw:
                y = abs(a*(index-disp) + b)
                rhs = y*y - k*n
                if gcd(y, n) != 1 or not rhs:
                    raise ValueError("nonunit requires separate direct gcd")
                factors = small_factors(rhs, rem, base) + split_native(rem)
                rows.append(encode_row(y, rhs, index, factors, cp, cq, columns))
            prepared.append(Polynomial(length, rows))
        result.append(prepared)
    return result


def add_weighted(pivots, vector, birth):
    # Each pivot keeps the smallest second-stream prefix that can supply it.
    while vector:
        bit = vector.bit_length()-1
        old = pivots.get(bit)
        if old is None:
            pivots[bit] = vector, birth
            break
        other, earlier = old
        if birth < earlier:
            pivots[bit] = vector, birth
            vector, birth, other = other, earlier, vector
        vector ^= other


def thresholds(first, second):
    pivots = {}
    for j, poly in enumerate(second, 1):
        for row in poly.rows:
            add_weighted(pivots, row.vector, j)
    yield pivots.get(0, (0, None))[1]
    for poly in first:
        for row in poly.rows:
            add_weighted(pivots, row.vector, 0)
        yield pivots.get(0, (0, None))[1]


def positions(polys):
    return list(itertools.accumulate((p.length for p in polys), initial=0))


def direct_productive(rows):
    """Unweighted criterion for the explicit augmented row space."""
    pivots = {}
    for row in rows:
        x = row.vector
        while x > 1:
            bit = x.bit_length()-1
            if bit not in pivots:
                pivots[bit] = x
                break
            x ^= pivots[bit]
        else:
            if x:
                return True
    return False


def rows_of(stream, length):
    return itertools.chain.from_iterable(poly.rows for poly in stream[:length])


def square_witness(n, families, lengths):
    """Test ordinary signed parity dependencies by exact integer squares and gcds."""
    inputs = []
    pivots = {}
    for rank, (family, length) in enumerate(zip(families, lengths), 1):
        for ordinal, poly in enumerate(family[:length], 1):
            for row in poly.rows:
                support = 1 << len(inputs)
                inputs.append((row, f"{rank}:{ordinal}:{row.index}"))
                mask = row.vector >> 1
                while mask:
                    bit = mask.bit_length()-1
                    if bit not in pivots:
                        pivots[bit] = mask, support
                        break
                    other, source = pivots[bit]
                    mask ^= other
                    support ^= source
                else:
                    left = rhs = 1
                    ids = []
                    while support:
                        low = support & -support
                        part, name = inputs[low.bit_length()-1]
                        support ^= low
                        left = left*part.y % n
                        rhs *= part.rhs
                        ids.append(name)
                    if rhs <= 0:
                        raise ValueError("invalid signed dependency")
                    root = isqrt(rhs)
                    if root*root != rhs or (left*left-rhs) % n:
                        raise ValueError("not an integer square relation")
                    factor = gcd(left-root, n)
                    if 1 < factor < n:
                        return factor, ",".join(ids)
    raise ValueError("rank result lacks a factor witness")


def minimum_pair(families, validate):
    costs = [positions(f) for f in families]
    best = solitary = None
    frontier_points = 0
    for a, b in itertools.combinations(range(len(families)), 2):
        prev = None
        limits = list(thresholds(families[a], families[b]))
        for i, j in enumerate(limits):
            if prev is not None and (j is None or j > prev):
                raise ValueError("inconsistent prefix frontier")
            corner = j is not None and j != prev
            if corner and validate:
                rows = itertools.chain(rows_of(families[a], i), rows_of(families[b], j))
                if not direct_productive(rows):
                    raise ValueError("unweighted check rejected a minimal successful prefix")
            end_of_plateau = i == len(limits)-1 or limits[i+1] != j
            if validate and end_of_plateau and j != 0:
                last_miss = len(families[b]) if j is None else j-1
                rows = itertools.chain(rows_of(families[a], i), rows_of(families[b], last_miss))
                if direct_productive(rows):
                    raise ValueError("unweighted check found a factor at a reported maximal miss")
            if corner:
                frontier_points += 1
                lengths = [0]*len(families)
                lengths[a], lengths[b] = i, j
                selected = (costs[a][i]+costs[b][j], int(i>0)+int(j>0), tuple(lengths))
                if best is None or selected < best:
                    best = selected
                if selected[1] == 1 and (solitary is None or selected < solitary):
                    solitary = selected
            prev = j
            if j == 0:
                break
    return best, solitary, frontier_points


def run(args):
    with args.labels.open() as f:
        labels = {r["n_hex"]: (int(r["p_hex"], 16), int(r["q_hex"], 16))
                  for r in csv.DictReader(f, delimiter="\t")}
    w = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    w.writerow("seed id bits n_hex rank1_positions best_solo_positions best_pair_positions active_families lengths best_solo_lengths verified_corners p q witness".split())
    for bundle in itertools.zip_longest(*(read_trace(path) for path in args.traces)):
        if None in bundle or len({r[0] for r in bundle}) != 1:
            raise ValueError("unsynchronized rank traces")
        key = bundle[0][0]
        n = int(key[3], 16)
        p, q = labels[key[3]]
        families = encode(n, p, q, [raw for _, raw in bundle])
        best, solo, corners = minimum_pair(families, True)
        if best is None:
            w.writerow([*key, "-", "-", "-", 0, "-", "-", corners, "-", "-", "-"])
            continue
        first = next(thresholds([], families[0]))
        single = positions(families[0])[first] if first is not None else "-"
        factor, witness = square_witness(n, families, best[2])
        if factor not in (p, q):
            raise ValueError("wrong factor")
        w.writerow([*key, single, solo[0] if solo else "-", best[0], best[1],
                    ",".join(map(str, best[2])), ",".join(map(str, solo[2])) if solo else "-",
                    corners, min(factor, n//factor), max(factor, n//factor), witness])
        sys.stdout.flush()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("labels", type=Path)
    ap.add_argument("traces", type=Path, nargs=4)
    run(ap.parse_args())
