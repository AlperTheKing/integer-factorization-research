"""Check all-position oracle rows by independent PARI factorization of entire signed norms."""
import argparse
from collections import Counter
import csv
import ctypes as ct
from itertools import zip_longest
from math import prod
from pathlib import Path
import re

LIMIT = 1 << 20
FACTOR_ROW = re.compile(rb"\[\s*(\d+)\s+(\d+)\s*\]")


class Pari:
    def __init__(self, lib):
        self.lib = ct.CDLL(str(lib))
        gen, word = ct.c_void_p, ct.c_ulong
        for name, result, args in [
            ("pari_init", None, [ct.c_size_t, word]), ("pari_close", None, []),
            ("get_avma", word, []), ("set_avma", None, [word]), ("pari_free", None, [gen]),
            ("strtoi", gen, [ct.c_char_p]), ("factorint", gen, [gen, ct.c_long]),
            ("GENtostr", gen, [gen]), ("isprime", ct.c_long, [gen]),
        ]:
            fn = getattr(self.lib, name)
            fn.restype, fn.argtypes = result, args
        self.lib.pari_init(16 * 1024**2, 65536)
        self.proved = set()

    def factors(self, n):
        p = self.lib
        stack = p.get_avma()
        try:
            matrix = p.factorint(p.strtoi(str(n).encode()), 0)
            ptr = p.GENtostr(matrix)
            try:
                pairs = [(int(v), int(e)) for v, e in FACTOR_ROW.findall(ct.string_at(ptr))]
            finally:
                p.pari_free(ptr)
            if prod(v**e for v,e in pairs) != n:
                raise ValueError("incomplete PARI factorization")
            for v, _ in pairs:
                if v not in self.proved:
                    if not p.isprime(p.strtoi(str(v).encode())):
                        raise ValueError("composite PARI factor")
                    self.proved.add(v)
            return pairs
        finally:
            p.set_avma(stack)


def expanded_polys(stream):
    rows = {}
    header = None
    for line in stream:
        tag, *fields = line.split()
        if tag == "I":
            if header is not None:
                raise ValueError("missing polynomial footer")
            seed, ident, bits, hx = fields
            ordinal = 0
        elif tag == "P":
            if header is not None:
                raise ValueError("missing polynomial footer")
            ordinal += 1
            header = (seed, ident, bits, hx, ordinal, list(map(int, fields)))
        elif tag == "R":
            i, rem, p, q = map(int, fields)
            if header is None or i in rows or not 0 <= i < header[-1][0]:
                raise ValueError("invalid expanded index")
            rows[i] = (rem, p, q)
        elif tag == "C":
            if header is None or int(fields[0]) != header[-1][0] or int(fields[2]) != len(rows):
                raise ValueError("invalid expanded counts")
            yield header, rows
            rows, header = {}, None
        elif tag != "Z" or header is not None:
            raise ValueError("invalid geometry stream")
    if header is not None:
        raise ValueError("incomplete final polynomial")


def verify(pari, geometry, expanded):
    audit = Counter()
    witnesses = set()
    seen = set()
    for g, entry in zip_longest(csv.DictReader(geometry, delimiter="\t"), expanded_polys(expanded)):
        if g is None or entry is None:
            raise ValueError("trace horizons differ")
        (seed, ident, bits, hx, pol, hdr), rows = entry
        keys = ("seed", "id", "bits", "n_hex")
        length, disp, a, b, k, ev, pmax, *fb = hdr
        if (tuple(g[key] for key in keys) != (seed, ident, bits, hx) or int(g["poly"]) != pol or
                [int(g[key]) for key in ("length", "disp", "a", "b", "k", "pmax")] != hdr[:5]+[pmax]
                or list(map(int, g["fb"].split(","))) != fb):
            raise ValueError("geometry mismatch")
        n, c, base = int(hx, 16), int(g["c"]), set(fb)
        full = int(bits) in (72, 104) and pol == 1
        probes = set(range(length)) if full else {0, length-1, length//2-1, length//2}
        probes.update((n + 4051*pol + 1543*j) % length for j in range(4))
        extra = set()
        for i, (_, p, q) in rows.items():
            if p == q and p >= 1:
                key = hx, ("smooth" if p == 1 else "square")
                if key not in witnesses:
                    witnesses.add(key)
                    extra.add(i)
        seen.add(hx)
        audit["polynomials"] += 1
        audit["complete_polynomials"] += full
        audit["complete_positions"] += length if full else 0
        for i in probes | extra:
            x = i-disp
            raw = (a*x+b)**2-k*n
            value, remainder = divmod(raw, a)
            if remainder or value == 0 or value != (a*x+2*b)*x+c:
                raise ValueError("invalid signed norm")
            ext = [p for p,e in pari.factors(abs(value)) if p not in base for _ in range(e)]
            rem = prod(ext)
            if len(ext) <= 2 and all(p < LIMIT for p in ext):
                p,q = ([1] * (2-len(ext))) + sorted(ext)
                expected = rem,p,q
                kind = ("smooth" if p == q == 1 else "single" if p == 1 else
                        "square" if p == q else "two")
            elif pmax < rem < LIMIT:
                expected = rem,0,0
                kind = "old_opaque_only"
            else:
                expected = None
                kind = "ineligible"
            observed = rows.get(i)
            if observed != expected:
                raise ValueError(f"{hx} poly {pol} index {i}: expected {expected}, saw {observed}")
            source = "prespecified" if i in probes else "supplemental"
            audit[f"{source}_{kind}"] += 1
            audit[f"{source}_positions"] += 1
            audit["negative_norms"] += value < 0
    audit["inputs"] = len(seen)
    audit["inputs_with_square_witness"] = sum(kind == "square" for _,kind in witnesses)
    audit["inputs_with_smooth_witness"] = sum(kind == "smooth" for _,kind in witnesses)
    return audit


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("libpari", "geometry", "expanded"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    pari = Pari(args.libpari)
    try:
        with args.geometry.open() as geom, args.expanded.open() as expanded:
            for key, count in sorted(verify(pari, geom, expanded).items()):
                print(f"{key}\t{count}")
        print("endpoint_or_omission_mismatches\t0")
    finally:
        pari.lib.pari_close()
