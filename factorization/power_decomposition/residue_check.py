"""Independent exact-arithmetic oracle for the hidden-divisor stages."""
import argparse
from collections import Counter
import ctypes as C
import hashlib
import json
import math
from pathlib import Path
import platform
import random

from rust_check import Mpz, Z, function

HERE = Path(__file__).resolve().parent
MAX = 2**20-1


def isprime(x):
    return x>=2 and all(x%p for p in range(2,math.isqrt(x)+1))


def maximal_group_word(d):
    # Independently test Carmichael periods of individual prime powers.
    factors = []
    for p in range(2,d+2):
        if not isprime(p):
            continue
        exponent = 1
        best = 0
        while True:
            m = p**exponent
            period = m//4 if p==2 and exponent>=3 else (p-1)*p**(exponent-1)
            if d%period:
                break
            best = m
            exponent += 1
        if best:
            factors.append(best)
    word = 1
    for m in sorted(factors,reverse=True):
        if word*m < 2**64:
            word *= m
    return word


def rules(lib, mode):
    count = function(lib,"pp_hidden_count",[C.c_uint,C.c_bool],C.c_size_t)
    lookup = function(lib,"pp_hidden_rule",
                      [C.c_uint,C.c_size_t,C.POINTER(C.c_uint64),C.POINTER(C.c_uint),C.POINTER(C.c_uint64)],C.c_int)
    rules=[]
    sources=set()
    for i in range(count(mode,False)):
        m,t,src = C.c_uint64(),C.c_uint(),C.c_uint64()
        assert lookup(mode,i,m,t,src)==1 and src.value%m.value==0
        rules.append((m.value,t.value))
        sources.add(src.value)
    expected = {(maximal_group_word(k*t),t) for k in range(2,129) for t in range(1,min(mode+1,2)+1)}
    assert {x for x in expected if x[0] > 2**x[1]} == set(rules) and len(rules)==len(set(rules))
    assert count(mode,True)==len(sources)
    return rules


def oracle(n, rules):
    for m,t in rules:
        r = pow(n,t,m)
        s = r if t==1 else math.isqrt(r)
        if s**t==r and 1<s<=MAX and s<n and n%s==0:
            return s
    return 0


def main():
    parser=argparse.ArgumentParser()
    suffix = "dylib" if platform.system()=="Darwin" else "so"
    parser.add_argument("--library",type=Path,default=Path("/tmp/power-decomposition")/("libpp_hidden."+suffix))
    parser.add_argument("--gmp",type=Path,default=Path("/opt/homebrew/opt/gmp/lib")/("libgmp."+suffix))
    parser.add_argument("--modes",type=int,default=3,choices=(2,3))
    parser.add_argument("--out",type=Path,default=HERE/"residue_check.json")
    args=parser.parse_args()
    gmp,lib=C.CDLL(str(args.gmp)),C.CDLL(str(args.library))
    init=function(gmp,"__gmpz_init",[Z],None)
    clear=function(gmp,"__gmpz_clear",[Z],None)
    set_n=function(gmp,"__gmpz_set_str",[Z,C.c_char_p,C.c_int],C.c_int)
    get_word=function(gmp,"__gmpz_get_ui",[Z],C.c_ulong)
    find=function(lib,"pp_hidden",[Z,Z,C.c_uint],C.c_int)
    x,y=Mpz(),Mpz()
    init(x);init(y)
    schedules=[rules(lib,i) for i in range(args.modes)]
    counts=Counter()
    certified=[0]*args.modes
    maxbits=0

    def check(n,group,alias=False,guarantee=None):
        nonlocal maxbits
        maxbits=max(maxbits,n.bit_length())
        hx=format(n,"x").encode()
        for mode,schedule in enumerate(schedules):
            expected=oracle(n,schedule)
            assert set_n(x,hx,16)==0
            result=x if alias else y
            code=find(result,x,mode)
            assert code in (0,1)
            actual=get_word(result) if code else 0
            if mode<2 or n.bit_length()<192 or expected:
                assert expected==actual,(group,n.bit_length(),mode,expected,actual)
            if actual:
                assert 2<=actual<=MAX and actual<n and n%actual==0
            if guarantee:
                s,k,b=guarantee
                triggered=any(math.gcd(b,m)==1 and pow(b,k*t,m)==1 and s**t<m
                              for m,t in schedule)
                if triggered:
                    assert actual==s and code
                    certified[mode]+=1
            counts[group]+=1

    try:
        for n in range(1,8193):
            check(n,"exhaustive",n%43==0)
        # The prime b exceeds the public bound, so s is the only permitted
        # proper divisor. The expected hits require no hidden factor search.
        b=2**31-1
        small=[3,19,997,8191,65521,524287,1048573]
        assert all(isprime(s) for s in small) and isprime(b)
        for k in range(2,129):
            power=b**k
            for s in small:
                check(s*power,"guaranteed_and_uncovered",k%7==0,(s,k,b))
        rng=random.Random(497311)
        for width in (64,128,192,224,256,512,1024,4096,8192):
            for j in range(20):
                n=rng.getrandbits(width)|(1<<(width-1))
                check(n,"arbitrary",j%7==0)
        for n in (2**61-1,2**127-1,(2**31-1)**2,1048583*(2**31-1)**6):
            check(n,"large_factors")
        for bad in (b"0",b"-2",b"-100"):
            assert set_n(x,bad,10)==0
            for mode in range(args.modes):
                assert find(y,x,mode)==-1
                counts["invalid"]+=1
        assert set_n(x,b"23",10)==0
        assert find(y,x,99)==find(None,x,0)==find(y,None,0)==-1
        counts["invalid"]+=3
    finally:
        clear(x);clear(y)
    report={"checks":dict(counts),"total":sum(counts.values()),"max_bits":maxbits,
            "theorem_hits_by_mode":certified,
            "sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (args.library,Path(__file__))}}
    args.out.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
