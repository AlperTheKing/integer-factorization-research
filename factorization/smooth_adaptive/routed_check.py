"""Check the new routed and 128-weight builds against complete independently known products."""
import ctypes as C
import json
import random

from end_bench import HERE, BUILD, read_rows
from ref_check import DEFAULT, P, U, Z, PRIMES, decompose, load, read_z, set_z


def main():
    rng=random.Random(918713)
    values=[1,2,997,1009*1013,3**250*1019**2]
    for width in (64,65,511,512,513,1023,2048,2049,4095,4096,4097,8128,8191,8192,8193):
        values.extend([(1<<width)-1,(1<<(width-1))+1])
        values.extend(rng.getrandbits(width) | (1<<(width-1)) | 1 for _ in range(6))
    for r in read_rows(HERE/"discovery_inputs.tsv.gz"):
        values.append(int(r["n_hex"],16))
    cases=[(n,*decompose(n)) for n in values]
    g,_=load(DEFAULT)
    source,rem=Z(),Z()
    init=getattr(g,"__gmpz_init"); clear=getattr(g,"__gmpz_clear")
    init(C.byref(source)); init(C.byref(rem))
    receipt={}
    try:
        for filename,method in [("libsa_routed.dylib",5),("libsa_wide.dylib",4)]:
            lib=C.CDLL(str(BUILD/filename))
            for name,args,result in [("sa_new",[U],P),("sa_free",[P],None),
                    ("sa_extract",[P,P,C.POINTER(U),P,U],C.c_int),
                    ("sa_serial_stats",[P,C.POINTER(C.c_uint64)],None)]:
                fn=getattr(lib,name);fn.argtypes=args;fn.restype=result
            ctx=lib.sa_new(method); assert ctx
            try:
                out=(U*168)()
                for cap in (1,2):
                    for i,(n,exponents,residual) in enumerate(cases):
                        set_z(g,source,n)
                        target=C.byref(source if i%13==0 else rem)
                        assert lib.sa_extract(ctx,C.byref(source),out,target,cap)==1
                        assert list(out)==exponents and read_z(g,target)==residual
                counters=(C.c_uint64*5)();lib.sa_serial_stats(ctx,counters)
                if method==5: assert min(counters[3:])>0
                receipt[filename]=dict(cases=len(cases),caps=[1,2],counts=list(counters))
            finally: lib.sa_free(ctx)
    finally:
        clear(C.byref(source));clear(C.byref(rem))
    (HERE/"routed_check.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(receipt)

if __name__=="__main__":main()
