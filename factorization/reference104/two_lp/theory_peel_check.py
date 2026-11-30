"""Verify the blinded word compressor against the original native LP graphs."""
import argparse
import array
from collections import Counter, defaultdict
import csv
import ctypes as ct
import gzip
import hashlib
from itertools import groupby
from pathlib import Path
import struct
import sys

from theory_peel_build import DEFAULT, HERE

STATS = (
    "raw anchors rough_rows rough_unique squares private_once rejected_prime_groups opaque_groups "
    "private_prime_tests trial_divisors saturated_splits subtree_gcds opaque_rows decoded_double_rows "
    "smooth singles active1 active2 active3 active4 saturated1 saturated2 saturated3 saturated4 "
    "private1 private2 private3 private4 reserved28 reserved29 reserved30 reserved31"
).split()
assert len(STATS) == 32
U64 = ct.c_uint64
U8 = ct.c_uint8


def load(path):
    f = ct.CDLL(str(path)).theory_peel
    wordptr = ct.POINTER(U64)
    f.argtypes = [wordptr, ct.c_size_t, U64, U64, U64, ct.c_uint, wordptr,
                  wordptr, ct.POINTER(U8), wordptr]
    f.restype = ct.c_int
    return f


def call(f, raw, p, l, limit, passes):
    n = len(raw)
    source = (U64*n).from_buffer(raw)
    a, b, kinds, stats = (U64*n)(), (U64*n)(), (U8*n)(), (U64*32)()
    assert f(source, n, p, l, limit, passes, a, b, kinds, stats) == 1
    return a, b, kinds, dict(zip(STATS, stats))


def bridges(edges):
    """Tarjan bridge search on distinct nonloop unordered edges, without recursion."""
    adj = defaultdict(list)
    for a, b in edges:
        if a == b:
            continue
        adj[a].append(b)
        adj[b].append(a)
    disc, low, parent, result = {}, {}, {}, set()
    for start in adj:
        if start in disc:
            continue
        disc[start] = low[start] = len(disc)
        parent[start] = None
        stack = [(start, iter(adj[start]))]
        while stack:
            x, neighbours = stack[-1]
            y = next(neighbours, None)
            if y is None:
                stack.pop()
                par = parent[x]
                if par is not None:
                    if low[x] > disc[par]:
                        result.add((min(x, par), max(x, par)))
                    low[par] = min(low[par], low[x])
            elif y not in disc:
                disc[y] = low[y] = len(disc)
                parent[y] = x
                stack.append((y, iter(adj[y])))
            elif y != parent[x]:
                low[x] = min(low[x], disc[y])
    return result


class Forest:
    def __init__(self):
        self.parent = {}
        self.nullity = 0

    def find(self, x):
        while x != self.parent.setdefault(x, x):
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def edge(self, a, b):
        u, v = self.find(a), self.find(b)
        if u == v:
            self.nullity += 1
        else:
            self.parent[u] = v


def check_one(backend, raw, exact, bounds, passes):
    a, b, kinds, stats = call(backend, raw, *bounds, passes)
    multiplicity = Counter(e for e in exact if e != (0, 0))
    cut = bridges(multiplicity)
    native, encoded = Forest(), Forest()
    removed = 0
    digest = hashlib.sha256()
    for i, edge in enumerate(exact):
        kind = kinds[i]
        if edge != (0, 0):
            native.edge(*edge)
        if kind == 0:
            assert a[i] == b[i] == 0
            if edge != (0, 0):
                assert edge in cut and multiplicity[edge] == 1
                removed += 1
        elif kind == 1:
            assert (a[i], b[i]) == edge, (i, raw[i], (a[i], b[i]), edge)
        elif kind == 2:
            assert 1 < edge[0] < edge[1] and edge[0]*edge[1] == raw[i]
            assert edge in cut and multiplicity[edge] > 1 and (a[i], b[i]) == (1, raw[i])
        else:
            raise ValueError(kind)
        if kind:
            encoded.edge(a[i], b[i])
            digest.update(struct.pack("<QBQQ", i+1, kind, a[i], b[i]))
        assert native.nullity == encoded.nullity, (i, native.nullity, encoded.nullity)
    return dict(native_nullity=native.nullity, encoded_nullity=encoded.nullity,
                native_doubles_removed=removed, sha256=digest.hexdigest(), **stats)


def fixtures(backend):
    p, l, lim = 19, 90, 1710
    # Includes a disconnected cycle, parallel edges, square, repeated rejected
    # prime, isolated semiprime and a long path exposing leaves over two passes.
    rows = [(1,(1,1)), (23,(1,23)), (37,(1,37)), (851,(23,37)),
            (29*31,(29,31)),(31*41,(31,41)),(29*41,(29,41)),
            (401,(0,0)),(401,(0,0)),(23*23,(23,23)),(37*43,(37,43)),
            (23*47,(23,47)),(23*47,(23,47)),(43*29,(29,43)),
            (29*53,(29,53)),(29*53,(29,53)),(31*47,(31,47))]
    for sample in (rows, rows[7:10], rows[10:12]*2, rows[3:7], rows[:4]):
        raw = array.array("Q", (r for r,_ in sample))
        for passes in (1,2,4):
            check_one(backend, raw, [e for _,e in sample], (p,l,lim), passes)


def replay(backend, path, passes):
    out = []
    with gzip.open(path, "rt", newline="") as f:
        rows = csv.DictReader(f, delimiter="\t")
        for n, group in groupby(rows, key=lambda r:r["n_hex"]):
            raw, exact = array.array("Q"), []
            for r in group:
                p, l, lim = int(r["fb_max"]), int(r["L"]), int(r["R"])
                w = int(r["rest_hex"], 16)
                raw.append(w if w <= lim else 0)
                assert r["accepted"] == r["native_kept"] and int(r["seq"]) == len(raw)
                exact.append((int(r["lp1"]), int(r["lp2"])))
            entry = check_one(backend, raw, exact, (p,l,lim), passes)
            out.append(dict(bits=int(n,16).bit_length(), n_hex=n, passes=passes, **entry))
            print(len(out), n, entry["encoded_nullity"], entry["private_prime_tests"], flush=True)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lib", type=Path, default=DEFAULT/("peel.dylib" if sys.platform == "darwin" else "peel.so"))
    p.add_argument("--raw", type=Path)
    p.add_argument("--passes", type=int, default=2)
    p.add_argument("--output", type=Path, default=HERE/"theory_peel_stats.tsv")
    a = p.parse_args()
    backend = load(a.lib)
    fixtures(backend)
    if a.raw:
        result = replay(backend, a.raw, a.passes)
        with a.output.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(result[0]), delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(result)
        print({k:sum(r[k] for r in result) for k in STATS+["encoded_nullity","native_doubles_removed"]})
    else:
        print("Independent bridge, prefix-nullity and endpoint fixtures passed.")


if __name__ == "__main__":
    main()
