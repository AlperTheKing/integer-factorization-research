"""Compare the post-Brent adapter with a separate stock search and integer-power oracle."""
from collections import Counter
import ctypes as ct
import json
import os
from pathlib import Path

from sequence_check import HERE, Mpz, Z, INT, UINT, digest, function

BOUND = 2**28 - 1


def remove(n, divisor):
    k = 0
    while n % divisor == 0:
        n //= divisor
        k += 1
    return n, k


def is_power(n, degree):
    lo, hi = 0, 1 << ((n.bit_length() + degree - 1) // degree)
    while lo + 1 < hi:
        mid = (lo + hi)//2
        if mid**degree <= n:
            lo = mid
        else:
            hi = mid
    return lo**degree == n or hi**degree == n


def expected(n, d, probe):
    if d <= 1 or d >= n:
        return "invalid", 0
    r, m = remove(n, d)
    if m < 2 or r == 1:
        return "ineligible", 0
    if r <= BOUND:
        return "direct-small", r
    if m > 128:
        return "degree-limit", 0
    q = probe(r)
    if not q:
        return "Brent-miss", 0
    assert 1 < q < r and r % q == 0
    for name, c in (("Brent-factor", q), ("stripped-residual", remove(r,q)[0])):
        if 2 <= c <= BOUND and c != d and is_power(r//c,m):
            return name, c
    return "root-miss", 0


def main():
    seed = 417713
    os.environ["PROBE_ROTATION_SEED"] = str(seed)
    receipt=json.loads((HERE/"residual_brent_build.json").read_text())
    library=Path(receipt["command"][-1])
    provider=Path(receipt["provider"])
    for p in (library, provider):
        assert digest(p) == receipt["sha256"][p.name]
    os.environ["SEQUENCE_BRENT_LIB"] = str(provider)
    gmp=ct.CDLL("/opt/homebrew/opt/gmp/lib/libgmp.dylib")
    init=function(gmp,"__gmpz_init",[Z],None)
    clear=function(gmp,"__gmpz_clear",[Z],None)
    load=function(gmp,"__gmpz_set_str",[Z,ct.c_char_p,INT],INT)
    get=function(gmp,"__gmpz_get_str",[ct.c_void_p,INT,Z],ct.c_void_p)
    ref=ct.CDLL(str(library)); stock=ct.CDLL(str(provider))
    assert function(ref,"pp_refine_init",[],INT)()==1
    assert function(stock,"pp_hidden_init_mode",[UINT],INT)(0)==1
    refine=function(ref,"pp_refine",[Z,Z,Z],INT)
    brent=function(stock,"pp_hidden",[Z,Z,UINT],INT)
    n,d,out,probe_n,probe_out=(Mpz() for _ in range(5))
    regs=(n,d,out,probe_n,probe_out)
    for x in regs:
        init(x)
    def write(z, value):
        assert load(z,format(value,"x").encode(),16)==0
    def read(z):
        size = max(32, abs(z.size)*16+8)
        buf=ct.create_string_buffer(size)
        get(buf,16,z)
        return int(buf.value,16)
    def probe(value):
        write(probe_n,value)
        result=brent(probe_out,probe_n,0)
        assert result in (0,1)
        return read(probe_out) if result else 0

    # Cover the common small residual, both Brent proposal routes, root rejections,
    # composite d, null/invalid inputs, and strict multiplier/degree boundaries.
    fixtures=[(0,7),(4,0),(10,-3),(35,1),(35,35),(35,37),(35,6),
              (7**5,7),(7*1009,7),(6**7*2,6),(13**18*15,13),
              (7**5*BOUND,7),(7**5*(BOUND+1),7),(7**129*19,7),
              (7**129*(2*1009**3),7),(7**4*(2*1009**4),7),
              (7**6*(13*2**42),7),(7**6*(2*1009*1000003*101),7),
              (7**6*2147483647,7),(1009**6*(103*257**6),1009)]
    for j in range(12):
        fixtures.append(((101+2*j)**5*((31+2*j)*(2**(30+5*j))),101+2*j))
    counts=Counter()
    try:
        for value, divisor in fixtures:
            kind,candidate=expected(value,divisor,probe)
            counts[kind]+=1
            if candidate:
                r,m=remove(value,divisor)
                assert 1<candidate<=BOUND and candidate!=divisor and r%candidate==0
                assert is_power(r//candidate,m) and is_power(value//candidate,m)
            for alias in ("separate","n","d"):
                write(n,value);write(d,divisor);write(out,923)
                destination={"separate":out,"n":n,"d":d}[alias]
                previous=read(destination)
                assert refine(destination,n,d)==int(bool(candidate)), (kind,value,divisor)
                assert read(destination)==(candidate or previous)
        assert refine(None,n,d)==refine(out,None,d)==refine(out,n,None)==0
        for k in ("invalid","ineligible","direct-small","degree-limit","Brent-factor",
                  "stripped-residual","root-miss","Brent-miss"):
            assert counts[k]>0,k
    finally:
        for x in regs:
            clear(x)
    audit=dict(cases=len(fixtures),alias_variants=3,null_checks=3,oracle_routes=dict(counts),seed=seed,
               sha256={p.name:digest(p) for p in (library,provider,Path(__file__))})
    (HERE/"residual_brent_check.json").write_text(json.dumps(audit,indent=2)+"\n")
    print(audit)


if __name__=="__main__":
    main()
