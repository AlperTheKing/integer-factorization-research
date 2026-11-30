"""Verify splits and dispatch order using independent valuations and direct provider calls."""
from collections import Counter
import ctypes as C
from functools import lru_cache
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "power_decomposition"))
from rust_check import Mpz, Z, function

LIMIT = 65535
BOUND = (1 << 28) - 1
SEED = 491993
UINT, INT = C.c_uint, C.c_int


def prime_list(bound):
    a = bytearray(b"\1") * (bound + 1)
    a[:2] = b"\0\0"
    for i in range(2, math.isqrt(bound)+1):
        if a[i]:
            start = i*i
            a[start::i] = b"\0" * len(a[start::i])
    return [i for i, bit in enumerate(a) if bit]


def small_factors(n):
    parts = {}
    p = 2
    while p*p <= n:
        while n % p == 0:
            n //= p
            parts[p] = parts.get(p, 0) + 1
        p += 1
    if n > 1:
        parts[n] = 1
    return parts


def strata(parts):
    small = {p: e for p, e in parts.items() if p <= LIMIT}
    return (math.prod(small), math.prod(p for p, e in small.items() if e == 1),
            math.prod(p**e for p, e in small.items()))


def root_check(value, divisor, degree, primes):
    if not 1 < divisor <= BOUND or value % divisor:
        return False
    reduced = value // divisor
    for p in primes:
        e = 0
        while reduced % p == 0:
            reduced //= p
            e += 1
        if e % degree:
            return False
    assert reduced == 1
    return True


def main():
    build = json.loads((HERE / "build.json").read_text())
    controls = json.loads((HERE / "controls_build.json").read_text())
    paths = {k: Path(v) for k, v in build["paths"].items()}
    for k, path in paths.items():
        assert sha256(path.read_bytes()).hexdigest() == build["sha256"][k]
    ctrl = Path(controls["binary"])
    assert sha256(ctrl.read_bytes()).hexdigest() == controls["sha256"][ctrl.name]
    assert not any(key in os.environ for key in
                   ("DISPATCH_COMPLETE_LIB", "DISPATCH_WIDE_LIB", "SEQUENCE_BROAD_LIB", "SEQUENCE_TAIL_LIB"))
    os.environ["PROBE_ROTATION_SEED"] = str(SEED)
    suffix = ctrl.suffix
    gmp = C.CDLL(str(paths["libgmp"+suffix]))
    init = function(gmp,"__gmpz_init",[Z],None)
    clear = function(gmp,"__gmpz_clear",[Z],None)
    put = function(gmp,"__gmpz_set_str",[Z,C.c_char_p,INT],INT)
    get = function(gmp,"__gmpz_get_str",[C.c_void_p,INT,Z],C.c_void_p)
    N,D = Mpz(),Mpz()
    init(N); init(D)
    def calls(path, modes):
        library = C.CDLL(str(path))
        setup = function(library,"pp_hidden_init_mode",[UINT],INT)
        assert all(setup(m) == 1 for m in modes)
        return function(library,"pp_hidden",[Z,Z,UINT],INT)

    def native(fn,value,mode,alias=False,flags=None):
        assert put(N,format(value,"x").encode(),16)==put(D,b"f",16)==0
        dst = N if alias else D
        rc = fn(dst,N,mode) if flags is None else fn(dst,N,mode,flags)
        buf = C.create_string_buffer(len(format(abs(value),"x"))+32)
        get(buf,16,dst)
        out = int(buf.value,16)
        assert rc in (0,1) and (1 < out < value and value%out==0 if rc else out==(value if alias else 15))
        return out if rc else 0

    api = paths["libdispatch"+suffix]
    fall = calls(paths["libwide_ref"+suffix], [0])
    complete = calls(paths["libcomplete_sequence"+suffix],[0])
    normal = calls(api, range(5))
    raw = calls(paths["libdispatch_raw"+suffix],[0])
    residual = calls(paths["libdispatch_residual"+suffix],[0])
    control = calls(ctrl,[0,1])
    replay = function(C.CDLL(str(api)),"pp_dispatch_replay",[Z,Z,UINT,C.POINTER(INT)],INT)

    @lru_cache(None)
    def stock(n):
        return native(fall,n,0)

    @lru_cache(None)
    def wheel(n):
        return native(complete,n,0)

    product = math.prod(prime_list(LIMIT))
    q, s = 2147483647, 65537
    labels = [
        {}, {2:1}, {7:1}, {65521:1}, {s:1}, {2:1,3:1,5:1}, {11:2}, {11:3,17:5},
        {65519:1,65521:1,127:7,q:7}, {65519:1,65521:1,q:7}, {127:8,65521:1,q:7},
        {3:3,11:2,q:1}, {10007:2,65537:1}, {10007:2,65537:2},
        {10007:5,65537:1,q:5}, {10007:13,65537:1,q:13}, {10007:131,65537:1,q:131},
        {10007:7,10009:7,s:1,q:7}, {10007:2,s:2,q:1}, {s:1,q:1}, {q:1},
        {s:1,q:13}, {10007:7,65521:1,q:7}, {10007:7,65521:2,q:7},
        {10007:6,65537:6,268435399:1},
    ]
    for p in {p for parts in labels for p in parts}: assert small_factors(p)=={p:1}
    for n in range(1,4097):
        d,c,u = strata(small_factors(n))
        assert d==math.gcd(n,product) and c==d//math.gcd(d,n//d) and math.gcd(c,n//c)==1
        assert u == n
    hits = Counter()
    patterns = Counter()
    cases = 0
    count = 0
    try:
        for parts in labels:
            n = math.prod(p**e for p,e in parts.items())
            d,c,u = strata(parts)
            assert d==math.gcd(n,product) and c==d//math.gcd(d,n//d) and math.gcd(u,n//u)==1
            repeated = 1<d<n and c==1
            if repeated:
                m = min(e for p,e in parts.items() if p <= LIMIT)
                r = n//(d**m)
                assert m>=2 and r%d and n==d**m*r
            for mode in range(5):
                flags = [-2]*5
                expected = 0
                if mode!=1:
                    flags[0] = int(1<d<n)
                    if mode in (0,4) and d>1:
                        flags[1] = int(1<c<n)
                        if flags[1]: expected = c
                    if mode in (2,3) and 1<d<n: expected = d
                if mode==4 and repeated:
                    if 1<r<=BOUND:
                        expected = r
                        hits["bounded_residual"] += 1
                    elif r>BOUND:
                        x = wheel(r)
                        flags[2] = int(x>0)
                        if root_check(r,x,m,parts):
                            expected = x
                            hits["certified_residual_wheel"] += 1
                        elif x:
                            hits["failed_residual_certificate"] += 1
                    if not expected:
                        expected = d
                        flags[3] = 1
                if not expected and mode!=3:
                    expected = wheel(n)
                    flags[2] = int(expected>0)
                if not expected and mode==0 and 1<d<n:
                    expected = d
                    flags[3] = 1
                if not expected:
                    expected = stock(n)
                    flags[4] = int(expected>0)
                witness = (INT*5)()
                actual = native(replay,n,mode,flags=witness)
                assert (actual,list(witness)) == (expected,flags),(n,mode,actual,expected,list(witness),flags)
                assert native(normal,n,mode,alias=True) == expected
                if mode in (3,4): assert native(raw if mode==3 else residual,n,0) == expected
                patterns[f"{mode}/"+",".join(map(str,flags))] += 1
            saturated = (u if 1<u<n else d) if 1<d<n else stock(n)
            assert native(control,n,0)==native(control,n,0,alias=True)==saturated
            matched = c if 1<c<n else (d if 1<d<n else stock(n))
            if repeated:
                if 1<r<=BOUND:
                    matched = r
                elif r>BOUND:
                    x = stock(r)
                    if x:
                        if root_check(r,x,m,parts):
                            matched = x
                            hits["stock_factor_certificate"] += 1
                        else:
                            remainder = r
                            while remainder%x==0: remainder//=x
                            if root_check(r,remainder,m,parts):
                                matched = remainder
                                hits["stock_cofactor_certificate"] += 1
            assert native(control,n,1)==native(control,n,1,alias=True)==matched
            count += 2
            cases += 1
        for fn in (normal,control):
            assert fn(None,N,0)==fn(D,None,0)==fn(D,N,6)==-1
            for bad in (b"0",b"-a"):
                assert put(N,bad,16)==0 and put(D,b"f",16)==0 and fn(D,N,0)==-1
                buf=C.create_string_buffer(32)
                get(buf,16,D)
                assert buf.value==b"f"
        assert replay(D,N,0,None)==-1
    finally:
        clear(N);clear(D)
    assert hits["bounded_residual"] and hits["certified_residual_wheel"] and hits["failed_residual_certificate"]
    assert hits["stock_factor_certificate"] and hits["stock_cofactor_certificate"]
    report = dict(exhaustive_gcd_inputs=4096, structured_inputs=cases, main_trace_decisions=sum(patterns.values()),
                  matched_control_pairs=count, root_certificate_cases=hits, main_patterns=dict(sorted(patterns.items())),
                  seed=SEED, sha256={p.name:sha256(p.read_bytes()).hexdigest() for p in
                                        (Path(__file__),api,ctrl,paths["libwide_ref"+suffix],paths["libcomplete_sequence"+suffix])})
    (HERE/"check.json").write_text(json.dumps(report,indent=2)+"\n")
    print(cases, sum(patterns.values()), count, hits)


if __name__=="__main__":
    main()
