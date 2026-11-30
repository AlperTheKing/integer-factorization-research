"""Verify the affine exponent lattice and two constructive splits against the C API."""
import argparse
import ctypes as c
from math import gcd, isqrt, prod
from pathlib import Path
from random import Random


P = tuple(p for p in range(2, 128) if all(p % j for j in range(2, isqrt(p) + 1)))
GENERATORS = (3, 2, 5, 7, 11, 13, 19, 23, 29, 31, 37, 41)
LOG = {pow(3, i, 17): i for i in range(16)}
N = 29_213


def valuations(n):
    assert n > 0
    out = []
    for p in P:
        e = 0
        while n % p == 0:
            n //= p
            e += 1
        out.append(e)
    assert n == 1
    return out


def check_coset():
    rng = Random(170149)
    assert len(LOG) == 16 and len(P) == 31
    for target in LOG:
        for _ in range(50):
            z = [rng.randint(-12, 12) for _ in GENERATORS]
            e0 = LOG[target] + 16*z[0] - sum(e*LOG[p % 17] for p, e in zip(GENERATORS[1:], z[1:]))
            e = [e0, *z[1:]]
            value = prod(pow(p, k, 17) for p, k in zip(GENERATORS, e)) % 17
            assert value == target
            reverse = e[0] - LOG[target] + sum(x*LOG[p % 17] for p, x in zip(GENERATORS[1:], e[1:]))
            assert reverse == 16*z[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("library", type=Path)
    lib = c.CDLL(str(ap.parse_args().library.resolve()))
    check_coset()
    def fn(name, ret, *args):
        func = getattr(lib, name)
        func.restype, func.argtypes = ret, args
        return func
    I32, U32 = c.c_int32, c.c_uint32
    ptr = c.POINTER
    context = fn("sunit_context", c.c_void_p, c.c_char_p)(f"{N:x}".encode())
    assert context
    free = fn("sunit_free", None, c.c_void_p)
    relation = fn("sunit_relation", c.c_int, c.c_void_p, ptr(U32), U32, ptr(I32), U32,
                  ptr(I32), ptr(c.c_int), ptr(U32))
    split = fn("sunit_split", c.c_int, c.c_void_p, ptr(U32), U32, ptr(c.c_int64), c.c_char_p)
    ps = (U32 * len(P))(*P)
    rows = []
    for u, v in [(94_864, 3), (17_908, 1), (26_068, 1)]:
        d = u - v*N
        assert d and d % 17 == 0 and gcd(u, v) == 1
        eu, ev, ed = valuations(u), valuations(v), valuations(abs(d))
        e = [a-b for a, b in zip(eu, ev)]
        assert all(p in GENERATORS for p, x in zip(P, e) if x)
        assert sum(LOG[p % 17]*x for p, x in zip(P, e) if x) % 16 == LOG[N % 17]
        row = (I32 * len(P))()
        sig, bits = c.c_int(), U32()
        assert relation(context, ps, len(P), (I32*len(P))(*e), 17, row,
                        c.byref(sig), c.byref(bits)) == 1
        assert sig.value == (d < 0) and bits.value == 1
        assert list(row) == [a-b for a, b in zip(eu, ed)]
        rows.append((sig.value, list(row)))
    for indices in [(0,), (1, 2)]:
        terms = [rows[i] for i in indices]
        sums = [sum(v) for v in zip(*(exps for _, exps in terms))]
        assert sum(sign for sign, _ in terms) % 2 == 0 and all(e % 2 == 0 for e in sums)
        x = prod(pow(p, e//2, N) for p, e in zip(P, sums)) % N
        assert pow(x, 2, N) == 1 and {gcd(x-1,N), gcd(x+1,N)} == {131, 223}
        buf = c.create_string_buffer(40)
        rc = split(context, ps, len(P), (c.c_int64*len(P))(*sums), buf)
        assert rc == 1 and int(buf.value, 16) == gcd(x-1, N)
        print("rows", indices, "root", x, "factor", int(buf.value, 16))
    free(context)


if __name__ == "__main__":
    main()
