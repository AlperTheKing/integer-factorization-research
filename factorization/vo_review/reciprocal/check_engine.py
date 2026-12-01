"""Compare full extraction and event counters of three local libraries on labelled synthetic products."""
import argparse
import ctypes as ct
from pathlib import Path

class Word256(ct.Structure):
    _fields_=[("w",ct.c_uint64*4)]
    def integer(self):
        return sum(int(x)<<(64*i) for i,x in enumerate(self.w))
class Stats(ct.Structure):
    _fields_=[(name,ct.c_uint64) for name in ("families","polys","cands","surv_cands","full_rels","lp1_rels","lp2_rels","lp2_splits","lp_cycles","deps_tested")]+[(name,ct.c_uint32) for name in ("fb_size","M","n_tiles")]+[("mult_k",ct.c_int32)]+[(name,ct.c_double) for name in ("ms_sieve","ms_eval","ms_la")]

def bind(path):
    lib=ct.CDLL(str(path))
    lib.vo_ctx208_create.restype=ct.c_void_p
    lib.vo_ctx208_destroy.argtypes=(ct.c_void_p,)
    lib.vo_ctx208_destroy.restype=None
    lib.vo_siqs208_factor.argtypes=(ct.c_void_p,Word256,ct.POINTER(Stats))
    lib.vo_siqs208_factor.restype=Word256
    return lib

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--libs",type=Path,required=True)
    ap.add_argument("--inputs",type=Path,required=True)
    ap.add_argument("--rows",type=int,default=5)
    args=ap.parse_args()
    rows=[]
    for line in args.inputs.read_text().splitlines():
        if not line or line[0]=="#":continue
        w,i,n,p,q=map(int,line.split())
        assert p*q==n
        rows.append((w,i,n,p,q))
        if len(rows)==args.rows:break
    expected={}
    print("variant\tbits\tcase\tfactor\tpolys\tfull_relations\tdependencies")
    for name in ("base","chunk","direct"):
        lib=bind(args.libs/f"libvo208_{name}.dylib")
        ctx=lib.vo_ctx208_create()
        assert ctx
        try:
            for w,i,n,p,q in rows:
                arg=Word256((ct.c_uint64*4)(*((n>>(64*j))&((1<<64)-1) for j in range(4))))
                stats=Stats()
                f=lib.vo_siqs208_factor(ctx,arg,ct.byref(stats)).integer()
                assert f in (p,q), (name,n,f)
                result=(f,tuple(getattr(stats,key) for key,_ in Stats._fields_ if not key.startswith("ms_")))
                if name=="base":expected[n]=result
                else:assert result==expected[n], (name,n,result,expected[n])
                print(name,w,i,f,stats.polys,stats.full_rels,stats.deps_tested,sep="\t")
        finally:lib.vo_ctx208_destroy(ctx)

if __name__=="__main__":main()
