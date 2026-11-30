"""Check reference output via independent Python integer arithmetic and the public C ABI."""
import argparse
import concurrent.futures
import ctypes as c
import hashlib
import json
from pathlib import Path
import random

HERE=Path(__file__).resolve().parent
DEFAULT=Path("/private/tmp/smooth-adaptive/libsa_ref.dylib")
GMP=Path("/opt/homebrew/opt/gmp/lib/libgmp.dylib")
PRIMES=[p for p in range(2,998) if all(p % q for q in range(2,int(p**0.5)+1))]
U=c.c_uint32
P=c.c_void_p
VISIT=c.CFUNCTYPE(c.c_int,P,P,c.c_ulong)


class Z(c.Structure):
    _fields_=[("alloc",c.c_int),("size",c.c_int),("limbs",c.POINTER(c.c_ulong))]


def load(path):
    g=c.CDLL(str(GMP))
    lib=c.CDLL(str(path))
    for name,args,ret in [
        ("__gmpz_init",[P],None),("__gmpz_set_str",[P,c.c_char_p,c.c_int],c.c_int),
        ("__gmpz_get_str",[P,c.c_int,P],P),("__gmpz_clear",[P],None),
        ("__gmpz_sizeinbase",[P,c.c_int],c.c_size_t)]:
        f=getattr(g,name)
        f.argtypes=args
        f.restype=ret
    for name,args,ret in [
        ("sa_ref_new",[U],P),("sa_ref_free",[P],None),("sa_ref_extract",[P,P,c.POINTER(U),P,U],c.c_int),
        ("sa_ref_full",[P,P,VISIT,P],c.c_int)]:
        f=getattr(lib,name)
        f.argtypes=args
        f.restype=ret
    return g,lib


def read_z(g,value):
    buf=c.create_string_buffer(g.__gmpz_sizeinbase(value,16)+3)
    g.__gmpz_get_str(buf,16,value)
    return int(buf.value,16)


def set_z(g,z,num):
    assert g.__gmpz_set_str(c.byref(z),format(num,"x").encode(),16)==0


def decompose(n):
    out=[]
    for p in PRIMES:
        if p==2:
            e=(n & -n).bit_length()-1
            n >>= e
        else:
            e=0
            while not n%p:
                n//=p
                e+=1
        out.append(e)
    return out,n


def fixtures():
    rng=random.Random(9881751)
    ns=[*range(1,161),997,1009,1009**2,1009*1013,2**64-1,2**64,2**64+1,2**127-1,
        3**230*1009**3,997**300*1013**2,2**65536*997,2**96*3**29*997*1009*1013]
    for bits in (256,1024,2048,8192):
        for alphabet in ([3],rng.sample(PRIMES,8),PRIMES):
            for residual in (1,1009,(2**61-1)*1019):
                n=residual
                while n.bit_length()<bits:
                    n*=rng.choice(alphabet)
                ns.append(n)
    return [(n,*decompose(n)) for n in ns]


def check_method(g,lib,method,cases):
    ctx=lib.sa_ref_new(method)
    assert ctx
    z=Z(); residual=Z(); counts=(U*168)()
    g.__gmpz_init(c.byref(z)); g.__gmpz_init(c.byref(residual))
    calls=0
    try:
        for cap in (1,2):
            for n,expected,r in cases:
                set_z(g,z,n)
                c.memset(counts,0xff,c.sizeof(counts))
                assert lib.sa_ref_extract(ctx,c.byref(z),counts,c.byref(residual),cap)==1,(method,cap,n.bit_length())
                assert list(counts)==expected,(method,cap,n.bit_length(),r)
                assert read_z(g,c.byref(residual))==r
                assert read_z(g,c.byref(z))==n
                calls+=1
        set_z(g,z,0)
        assert not lib.sa_ref_extract(ctx,c.byref(z),counts,c.byref(residual),1)
        set_z(g,z,-3)
        assert not lib.sa_ref_extract(ctx,c.byref(z),counts,c.byref(residual),2)
        set_z(g,z,5)
        assert not lib.sa_ref_extract(ctx,c.byref(z),counts,c.byref(z),1)
        assert not lib.sa_ref_extract(ctx,c.byref(z),counts,c.byref(residual),0)
        return calls
    finally:
        g.__gmpz_clear(c.byref(z)); g.__gmpz_clear(c.byref(residual)); lib.sa_ref_free(ctx)


def check_visitor(g,lib):
    ctx=lib.sa_ref_new(5); z=Z(); g.__gmpz_init(c.byref(z))
    samples=[{}, {2:1}, {997:3,1009:5,1013:1}, {127:7,2**61-1:2}]
    try:
        for factors in samples:
            n=1
            for p,e in factors.items(): n*=p**e
            set_z(g,z,n)
            observed=[]
            @VISIT
            def collect(_user,p,e):
                observed.append((read_z(g,p),e)); return 1
            assert lib.sa_ref_full(ctx,c.byref(z),collect,None)==1
            assert sorted(observed)==sorted(factors.items())
        @VISIT
        def refuse(_user,_p,_e): return 0
        assert not lib.sa_ref_full(ctx,c.byref(z),refuse,None)
    finally:
        g.__gmpz_clear(c.byref(z)); lib.sa_ref_free(ctx)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lib",type=Path,default=DEFAULT)
    path=parser.parse_args().lib
    g,lib=load(path); cases=fixtures()
    assert len(PRIMES)==168 and PRIMES[-1]==997 and not lib.sa_ref_new(12)
    methods={m:check_method(g,lib,m,cases) for m in range(12)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        jobs=[pool.submit(check_method,g,lib,m,cases[-12:]) for m in (2,3,6,10,11,3,6,11)]
        concurrent_calls=sum(job.result() for job in jobs)
    check_visitor(g,lib)
    record=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),fixtures=len(cases),
                calls_by_method=methods,concurrent_interleaved_calls=concurrent_calls,
                largest_input_bits=max(n.bit_length() for n,_,_ in cases),
                visitor_fixtures=4,visitor_early_stop_checked=True)
    (HERE/"ref_check.json").write_text(json.dumps(record,indent=2)+"\n")
    print(record)


if __name__=="__main__": main()
