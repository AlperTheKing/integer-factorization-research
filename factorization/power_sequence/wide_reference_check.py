"""Independent smallest-prime and whole-gcd oracles for the new stock controls."""
import argparse
from collections import Counter
import ctypes as ct
import json
import math
import os
from pathlib import Path

from sequence_check import HERE, PREVIOUS, INT, UINT, Z, Mpz, digest, function


def prime(n):
    return n >= 2 and all(n % j for j in range(2, math.isqrt(n)+1))


def next_prime(n, step):
    while not prime(n):
        n += step
    return n


class Adapter:
    def __init__(self, path):
        self.library = ct.CDLL(str(path))
        self.init = function(self.library,"pp_hidden_init_mode",[UINT],INT)
        self.call = function(self.library,"pp_hidden",[Z,Z,UINT],INT)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full",action="store_true",
                        help="also construct both production 28-bit tables, in a separate non-timing run")
    args=parser.parse_args()
    os.environ["PROBE_ROTATION_SEED"]="423071"
    new=json.loads((HERE/"wide_reference_build.json").read_text())
    old=json.loads((PREVIOUS/"classical_build.json").read_text())
    paths=[Path(cmd[-1]) for cmd in new["commands"]]
    original=Path(old["command"][-1])
    for p in (*paths,original):
        assert new["sha256"][p.name]==digest(p)
    os.environ["SEQUENCE_BRENT_LIB"]=str(original)
    stock=Adapter(original)
    ref=Adapter(paths[0])
    shortref=Adapter(paths[0 if args.full else 1])
    batch=Adapter(paths[2 if args.full else 3])
    smallbatch=Adapter(paths[2])
    limit=(1<<(28 if args.full else 16))-1
    assert function(shortref.library,"pp_trial_limit",[],ct.c_ulong)()==limit
    assert function(batch.library,"pp_trial_limit",[],ct.c_ulong)()==limit
    assert stock.init(0)==ref.init(0)==ref.init(1)==smallbatch.init(0)==1
    assert shortref.init(2)==batch.init(1)==1
    gmp=ct.CDLL("/opt/homebrew/opt/gmp/lib/libgmp.dylib")
    init=function(gmp,"__gmpz_init",[Z],None); clear=function(gmp,"__gmpz_clear",[Z],None)
    load=function(gmp,"__gmpz_set_str",[Z,ct.c_char_p,INT],INT)
    get=function(gmp,"__gmpz_get_str",[ct.c_void_p,INT,Z],ct.c_void_p)
    value,output,direct_output=Mpz(),Mpz(),Mpz()
    regs=(value,output,direct_output)
    for reg in regs:
        init(reg)
    def set_value(z, n):
        assert not load(z,format(n,"x").encode(),16)
    def numeric(z):
        buf=ct.create_string_buffer(max(32,abs(z.size)*16+8))
        get(buf,16,z)
        return int(buf.value,16)
    def call(adapter, z, mode, n):
        set_value(value,n);set_value(z,911)
        code=adapter.call(z,value,mode)
        assert code in (0,1)
        d=numeric(z)
        if code:
            assert 1<d<n and n%d==0, (code,d,n)
            return d
        assert d==911
        return 0

    count=Counter(); randomized=Counter()
    try:
        for adapter,mode in ((shortref,2),(ref,0),(ref,1),(smallbatch,0),(batch,1)):
            assert adapter.call(None,value,mode)==adapter.call(output,None,mode)==-1
            assert adapter.call(output,value,99)==adapter.init(99)==-1
        last,over=next_prime(limit,-1),next_prime(limit+1,1)
        exponents=[{2:9,31:3,1031:1},{2:1},{3:1},{},{257:1,1009:1},{257:3,1009:6},
                   {last:2,over:3},{last:1},{over:2},{over:1,2147483647:1},
                   {257:1,1009:1,2147483647:5},{3:3,5:2,65537:4,2147483647:7},
                   {last:5,2147483647:2},{17:1,31:1,1009:1,65521:1,over:4}]
        # Exhaustively check both table policies through 1024 by trial division.
        for n in range(2,1025):
            residual=n;f={}
            for j in range(2,math.isqrt(n)+1):
                while residual%j==0:
                    f[j]=f.get(j,0)+1;residual//=j
            if residual>1:
                f[residual]=1
            exponents.append(f)
        for i,factors in enumerate(exponents):
            n=math.prod(p**e for p,e in factors.items())
            if i<14:
                assert all(prime(p) for p in factors)
            selected=sorted(p for p in factors if p<=limit)
            g=math.prod(selected)
            minprime=selected[0] if selected and selected[0]<n else 0
            whole=g if 1<g<n else 0
            assert call(shortref,output,2,n)==minprime
            assert call(batch,output,1,n)==whole
            count["smallest_oracle"]+=1;count["whole_gcd_oracle"]+=1
            if i<14:
                small_g=math.prod(p for p in factors if p<=65535)
                expected=small_g if 1<small_g<n else call(stock,direct_output,0,n)
                count["composite_small_gcd"]+=int(1<small_g<n and not prime(small_g))
                assert call(smallbatch,output,0,n)==expected
                count["batch16_or_original_brent"]+=1
                for mode in (0,1):
                    d=call(ref,output,mode,n)
                    assert call(ref,output,mode,n)==d
                    randomized[f"mode{mode}_proper"]+=bool(d)
                    randomized[f"mode{mode}_miss"]+=not d
        assert count["composite_small_gcd"] and all(randomized[f"mode{m}_proper"] for m in (0,1))
        for adapter,mode in ((shortref,2),(batch,1),(smallbatch,0)):
            example=31*127*1009**4
            set_value(value,example)
            d=call(adapter,output,mode,example)
            set_value(value,example)
            assert adapter.call(value,value,mode)==1 and numeric(value)==d
            count["alias"]+=1
    finally:
        for z in regs:
            clear(z)
    details=dict(trial_limit=limit,oracle_checks=dict(count),stock_checks=dict(randomized),
                 native_prefix_limb_bytes=function(shortref.library,"pp_trial_storage",[],ct.c_size_t)(),
                 batch_dso_initialized_limb_bytes=function(batch.library,"pp_trial_storage",[],ct.c_size_t)(),
                 sha256={p.name:digest(p) for p in (*paths,original,Path(__file__))})
    stem="wide_reference_full" if args.full else "wide_reference_check"
    (HERE/f"{stem}.json").write_text(json.dumps(details,indent=2)+"\n")
    print(limit,count,randomized)


if __name__=="__main__":
    main()
