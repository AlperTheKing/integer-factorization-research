"""Check post-divisor power certificates using independent Python integers."""
from collections import Counter
import ctypes as C
import hashlib
import json
from math import isqrt
from pathlib import Path
import platform
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent / "power_decomposition"))
from rust_check import Mpz, Z, function

BOUND = (1 << 28) - 1
DIR = Path("/tmp").resolve() / "power-sequence"
SUFFIX = "dylib" if platform.system()=="Darwin" else "so"


def iroot(n, m):
    low = 0
    high = 1 << ((n.bit_length()+m-1)//m)
    while low+1 < high:
        mid = (low+high)//2
        if mid**m <= n:
            low = mid
        else:
            high = mid
    return high if high**m <= n else low


def main():
    binary=DIR/f"libvaluation.{SUFFIX}"
    raw=(DIR/"valuation_tables.rs").read_text()
    wheels=[(int(e),int(b)) for e,b in re.findall(r"Wheel \{ e:(\d+), bound:(\d+),",raw)]
    assert len(wheels)==126
    g=C.CDLL(f"/opt/homebrew/opt/gmp/lib/libgmp.{SUFFIX}")
    k=C.CDLL(str(binary))
    init=function(g,"__gmpz_init",[Z],None)
    clear=function(g,"__gmpz_clear",[Z],None)
    put=function(g,"__gmpz_set_str",[Z,C.c_char_p,C.c_int],C.c_int)
    get=function(g,"__gmpz_get_ui",[Z],C.c_ulong)
    equal=function(g,"__gmpz_cmp",[Z,Z],C.c_int)
    refine=function(k,"pp_refine",[Z,Z,Z],C.c_int)
    assert function(k,"pp_refine_init",[],C.c_int)()==1
    n,d,out,unchanged=Mpz(),Mpz(),Mpz(),Mpz()
    for z in (n,d,out,unchanged):
        init(z)
    counts=Counter()
    max_bits=0
    def run(N,D,family,expected=None,alias=False):
        nonlocal max_bits
        max_bits=max(max_bits,N.bit_length())
        for ptr,i in ((n,N),(d,D),(out,123456789),(unchanged,D if alias else 123456789)):
            assert put(ptr,format(i,"x").encode(),16)==0
        dest=d if alias else out
        code=refine(dest,n,d)
        assert code in (0,1)
        c=get(dest) if code else 0
        res,m=N,0
        if 1<D<N:
            while res%D==0:
                res//=D;m+=1
        if c:
            assert m>=2 and 1<c<=BOUND and c!=D and c<N and res%c==0, (N,D,c)
            root=iroot(res//c,m)
            assert root**m*c==res and (D*root)**m*c==N
        else:
            assert equal(dest,unchanged)==0
        if expected is not None:
            assert c==expected,(family,N.bit_length(),m,D,c,expected)
        counts[family]+=1
        counts["certificates"]+=bool(c)
        return c
    try:
        for D in range(2,2049):
            for N in range(2*D,4097,D):
                if D>=N:continue
                residual,exp=N,0
                while residual%D==0:
                    residual//=D
                    exp+=1
                expected=residual if exp>=2 and residual>1 else 0
                run(N,D,"small",expected,alias=(N+D)%17==0)
        q=(1<<31)-1
        qs=(3,131071,1048573,16777213,134217689)
        assert all(all(p%a for a in range(2,isqrt(p)+1)) for p in qs)
        for m in range(2,129):
            limit=max((b for e,b in wheels if m%e==0),default=0)
            for s in qs:
                run(s*(65537*q)**m,65537,"known-primitive",s if s<=limit else 0,alias=m%3==0)
            # All factors of this r are above the permitted cofactor cap.
            run(q*(65537*((1<<61)-1))**m,65537,"no-small-factor",0)
            if limit>=77:
                # Nonunits in r, including when the given divisor is composite.
                assert run(77*(15*(2**3)*3**2*q)**m,15,"nonunits")
        run(7*13**157,13,"large-direct",7)
        run(7*(13*q)**157,13,"large-skipped",0)
        for N,D in ((0,0),(1,1),(91,1),(91,91),(91,13),(91,17),(-5,3),(36,-2)):
            run(N,D,"edge",0)
        for a,b,c in ((None,n,d),(out,None,d),(out,n,None)):
            assert refine(a,b,c)==0
            counts["null"]+=1
    finally:
        for z in (n,d,out,unchanged):
            clear(z)
    ans=dict(checks={k:v for k,v in counts.items() if k!="certificates"},certificates=counts["certificates"],
             cases=sum(v for k,v in counts.items() if k!="certificates"),maximum_input_bits=max_bits,
             sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in (binary,Path(__file__))})
    (HERE/"valuation_check.json").write_text(json.dumps(ans,indent=2)+"\n")
    print(ans)

if __name__=="__main__":
    main()
