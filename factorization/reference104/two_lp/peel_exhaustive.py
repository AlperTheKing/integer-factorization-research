"""Exhaust the native 2LP domain on a tiny alphabet, preserving original row IDs."""
import argparse
from collections import Counter
import ctypes
from hashlib import sha256
from itertools import combinations_with_replacement
import json
from math import gcd, isqrt, prod
from pathlib import Path

P, L, R = 7, 41, 287
ALPHABET = (1, 11, 13, 47, 53, 121, 143, 169, 187, 209, 221, 247)


def factors(n):
    result = []
    for p in range(2, isqrt(n) + 1):
        while n % p == 0:
            result.append(p)
            n //= p
    if n != 1:
        result.append(n)
    return result


def prime(n):
    return n >= 2 and all(n % d for d in range(2, isqrt(n) + 1))


def original_row(n):
    parts = factors(n)
    return n <= R and len(parts) <= 2 and all(P < p <= L for p in parts)


def reference_peel(rows, passes):
    # This implementation uses a direct product of the OTHER keys and singleton
    # anchors. It does not share the production squared-remainder/witness tree.
    tokens = [None] * len(rows)
    active, anchors = {}, set()
    for i, r in enumerate(rows):
        if r == 1:
            tokens[i] = (1, 1, 1)
        elif r <= L:
            tokens[i] = (1, 1, r)
            anchors.add(r)
        elif P * P < r <= R:
            s = isqrt(r)
            if s*s == r:
                tokens[i] = (1, s, s)
            else:
                active.setdefault(r, []).append(i)
    for turn in range(passes):
        keys = list(active)
        for r in keys:
            others = [*anchors, *(s for s in keys if s != r)]
            overlap = gcd(r, prod(others))
            if overlap == r and turn + 1 < passes:
                continue
            if overlap == r:
                a = next(g for s in others if 1 < (g := gcd(s, r)) < r)
                edge = (1, a, r//a)
            elif len(active[r]) > 1 and not prime(r):
                edge = (2, 1, r)
            else:
                edge = None
            for i in active.pop(r):
                tokens[i] = edge
    return tokens


class Native:
    def __init__(self, path):
        word = ctypes.c_uint64
        byte = ctypes.c_uint8
        self.lib = ctypes.CDLL(str(path))
        self.fn = self.lib.theory_peel
        self.fn.argtypes = [ctypes.POINTER(word), ctypes.c_size_t, word, word, word, ctypes.c_uint,
                            ctypes.POINTER(word), ctypes.POINTER(word), ctypes.POINTER(byte), ctypes.POINTER(word)]
        self.fn.restype = ctypes.c_int
        self.word, self.byte = word, byte

    def __call__(self, rows, passes):
        n = len(rows)
        arr = self.word * max(1, n)
        data, left, right = arr(*rows), arr(), arr()
        kinds, stats = (self.byte * max(1, n))(), (self.word * 32)()
        assert self.fn(data, n, P, L, R, passes, left, right, kinds, stats) == 1, (rows, passes)
        return [None if k == 0 else (k, left[i], right[i]) for i, k in enumerate(kinds[:n])]


def original_supports(rows):
    valid = [original_row(r) for r in rows]
    wanted = {}
    for mask in range(1 << len(rows)):
        indices = [i for i in range(len(rows)) if mask & (1 << i)]
        if all(valid[i] for i in indices):
            value = prod(rows[i] for i in indices)
            root = isqrt(value)
            if root*root == value:
                wanted[mask] = root
    return wanted


def encoded_supports(rows, edges):
    # Encode every literal prime and every opaque integer with its own bit. When
    # a second copy of a token cancels, multiply the candidate root by that token.
    terms = []
    for r, edge in zip(rows, edges, strict=True):
        if edge is None:
            terms.append(None)
            continue
        kind, a, b = edge
        assert a*b == r
        if kind == 2:
            assert (a,b) == (1,r) and original_row(r) and not prime(r)
        else:
            assert kind == 1 and all(x == 1 or P < x <= L and prime(x) for x in (a,b))
        terms.append([(1 << x, x) for x in (a,b) if x != 1])
    states = [(0, 1)]
    supports = {0: 1}
    for mask in range(1, 1 << len(rows)):
        bit = mask & -mask
        term, source = terms[bit.bit_length() - 1], states[mask ^ bit]
        if term is None or source is None:
            states.append(None)
            continue
        parity, root = source
        for column, value in term:
            if parity & column:
                root *= value
            parity ^= column
        states.append((parity, root))
        if not parity:
            supports[mask] = root
    return supports


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--library', type=Path, help='also verify a compiled theory_peel shared library')
    ap.add_argument('--output', type=Path)
    args = ap.parse_args()
    solvers = {'direct': reference_peel}
    if args.library:
        solvers['native'] = Native(args.library)
    assert P*P < R == P*L < P**3
    assert all(all(p > P for p in factors(r)) for r in ALPHABET)
    tally = Counter()
    per_size = []
    for size in range(6):
        by = Counter()
        for rows in combinations_with_replacement(ALPHABET, size):
            truth = original_supports(rows)
            by.update(multisets=1, masks=1 << size, dependencies=len(truth)-1)
            for passes in range(1,5):
                for name, solve in solvers.items():
                    got = encoded_supports(rows, solve(rows, passes))
                    assert got == truth, (name,rows,passes,truth,got)
        per_size.append(dict(size=size, **by));tally.update(by)
    fixtures = [(143,187,221), (143,143), (53,53), (47,47), (11,143,13),
                (143,209,247,143,187), (11,121), (187,209,143,247,221), (187,143,247,143)]
    fixture_rows = []
    for rows in fixtures:
        truth = original_supports(rows)
        passes_kinds = {}
        for passes in range(1,5):
            for name, solve in solvers.items():
                edges = solve(rows, passes)
                assert encoded_supports(rows, edges) == truth
                kinds = [0 if e is None else e[0] for e in edges]
                if name == 'direct':
                    passes_kinds[passes] = kinds
                else:
                    assert passes_kinds[passes] == kinds
        fixture_rows.append(dict(rows=rows, supports={k:v for k,v in truth.items() if k},
                                 row_kinds=passes_kinds))
    assert fixture_rows[0]['row_kinds'][1] == [1,1,1]
    assert fixture_rows[1]['row_kinds'][1] == [2,2]
    assert fixture_rows[2]['row_kinds'][1] == [0,0]
    assert fixture_rows[-1]['row_kinds'][1] == [0,1,0,1]
    assert fixture_rows[-1]['row_kinds'][2] == [0,2,0,2]
    output = dict(P=P,L=L,R=R,alphabet=ALPHABET,max_rows=5,passes=[1,2,3,4],
                  distinct_multisets=tally['multisets'],original_row_masks=tally['masks'],
                  nonempty_square_supports=tally['dependencies'],per_size=per_size,
                  solvers=list(solvers),encoded_masks_per_solver=tally['masks']*4,
                  nonempty_root_comparisons_per_solver=tally['dependencies']*4,
                  fixtures=fixture_rows,source_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
    if args.library:
        output['native_sha256'] = sha256(args.library.read_bytes()).hexdigest()
    content = json.dumps(output,indent=2)+'\n'
    if args.output:
        args.output.write_text(content)
    print(tally['multisets'],'multisets,',tally['masks'],'masks,',tally['dependencies'],
          'nonempty dependencies; full GF(2) supports and exact roots match for',', '.join(solvers))

if __name__ == '__main__':
    main()
