"""Compare the GMP-backed Rust methods with an independent integer oracle."""
import argparse
from collections import Counter
import ctypes as C
import hashlib
import json
import math
from pathlib import Path
import platform
import random

HERE = Path(__file__).resolve().parent


class Mpz(C.Structure):
    _fields_ = [("alloc", C.c_int), ("size", C.c_int), ("limbs", C.POINTER(C.c_ulong))]


Z = C.POINTER(Mpz)


def function(lib, name, arguments, result):
    fn = getattr(lib, name)
    fn.argtypes = arguments
    fn.restype = result
    return fn


def complete_small(limit):
    # Linear-memory independent oracle from exact prime factorizations.
    spf = list(range(limit + 1))
    for p in range(2, math.isqrt(limit) + 1):
        if spf[p] == p:
            for i in range(p*p, limit + 1, p):
                if spf[i] == i:
                    spf[i] = p
    yield (1, 1, 1)
    for n in range(2, limit + 1):
        t = n
        factors = []
        while t > 1:
            p = spf[t]
            e = 0
            while t % p == 0:
                t //= p
                e += 1
            factors.append((p, e))
        e = math.gcd(*(i for _, i in factors))
        yield n, math.prod(p ** (i//e) for p, i in factors), e


def slow_oracle(n):
    # Binary search powers using Python integers from largest exponent down.
    for exponent in range(n.bit_length()-1, 1, -1):
        upper = 1 << ((n.bit_length()+exponent-1)//exponent)
        lower = 2
        while lower <= upper:
            mid = (lower + upper)//2
            power = mid ** exponent
            if n == power:
                return mid, exponent
            if power < n:
                lower = mid + 1
            else:
                upper = mid - 1
    return n, 1


def cases(seed):
    rng = random.Random(seed)
    # The exponents of the prime factors of each selected base have gcd one.
    bases = [2, 3, 5, 29, 31, 37, 1009, 65537, (1 << 127) - 1,
             2**4 * 3**3, 3**6 * 5**5, 31**8 * 1009**3, 65537**21 * 31**4]
    exponents = [1,2,3,4,5,6,7,8,11,12,13,16,17,19,23,25,27,29,30,31,37,49,
                 64,77,81,97,127,128,131,169,243,252,257,1009]
    for b in bases:
        for e in exponents:
            yield "known_power", b**e, b, e
    # Every residual is coprime to anchor, and the known anchor occurs once.
    for bits in [64,128,512,2048,4096,8192,16384]:
        for p in [2,3,11,29,31,53]:
            for _ in range(6):
                t = rng.getrandbits(bits) | (1 << (bits-1))
                while t % p == 0:
                    t += 1
                e = rng.choice([1,2,3,6,7,12])
                b = p*t
                yield "wide_certified", b**e, b, e
    for bits in [20,55,64,128,256,512]:
        for _ in range(28):
            n = rng.getrandbits(bits) | (1 << (bits-1))
            yield "arbitrary", n, *slow_oracle(n)
    for b in [5, 31, 64, 127, 625, 8191, 65537]:
        for e in [2,3,4,6,7,11,17]:
            for delta in [-1, 1]:
                n = b**e + delta
                yield "adjacent", n, *slow_oracle(n)


def main():
    parser = argparse.ArgumentParser()
    suffix = "dylib" if platform.system()=="Darwin" else "so"
    parser.add_argument("--kernel", type=Path, default=Path("/tmp/power-decomposition")/("libpp_rust."+suffix))
    parser.add_argument("--gmp", type=Path, default=Path("/opt/homebrew/opt/gmp/lib")/("libgmp."+suffix))
    parser.add_argument("--small", type=int, default=65536)
    args = parser.parse_args()
    gmp, lib = C.CDLL(str(args.gmp)), C.CDLL(str(args.kernel))
    init = function(gmp, "__gmpz_init", [Z], None)
    clear = function(gmp, "__gmpz_clear", [Z], None)
    set_ui = function(gmp, "__gmpz_set_ui", [Z,C.c_ulong], None)
    get_ui = function(gmp, "__gmpz_get_ui", [Z], C.c_ulong)
    set_str = function(gmp, "__gmpz_set_str", [Z,C.c_char_p,C.c_int], C.c_int)
    get_str = function(gmp, "__gmpz_get_str", [C.c_void_p,C.c_int,Z], C.c_void_p)
    decompose = function(lib, "pp_rust", [Z,Z,C.c_uint], C.c_int)
    x,y = Mpz(), Mpz()
    init(x)
    init(y)
    counts = Counter()
    max_bits = 0
    try:
        for n,b,e in complete_small(args.small):
            set_ui(x,n)
            for method in (0,1):
                assert (decompose(y,x,method),get_ui(y))==(e,b), (n,b,e,method)
                counts["exhaustive"] += 1
        for name,n,b,e in cases(1625783):
            hx = format(n, "x").encode()
            max_bits = max(max_bits, n.bit_length())
            for method in (0,1):
                for alias in (False,True):
                    assert set_str(x,hx,16)==0
                    result = x if alias else y
                    out = C.create_string_buffer(len(hx)+2)
                    k = decompose(result,x,method)
                    get_str(out,16,result)
                    assert (k,int(out.value,16))==(e,b), (name,n.bit_length(),k,e,method,alias)
                    counts[name] += 1
        for invalid in (b"0",b"-1",b"-1024"):
            assert set_str(x,invalid,10)==0
            for method in (0,1):
                assert decompose(y,x,method)==-1
                counts["invalid"] += 1
        set_ui(x,2)
        assert decompose(y,x,2)==decompose(None,x,0)==decompose(y,None,1)==-1
        counts["invalid"] += 3
    finally:
        clear(x)
        clear(y)
    report = dict(counts=counts, correct_checks=sum(counts.values()), max_input_bits=max_bits,
                  exhaustive_inclusive=args.small,
                  hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in (args.kernel, args.gmp, Path(__file__))})
    (HERE/"rust_check.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    main()
