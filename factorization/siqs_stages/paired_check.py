"""Byte/route correctness only. Discards all timing fields."""
from collections import Counter
import ctypes as C
import json
import os
import subprocess

from paired_build import HERE,DEST,SERVICE,CHECK,BINARY,ident
from tifa_run import inputs
from tifa_check import validate
from bench import A4,RUST


def arithmetic():
    shared=DEST/"kernel.dylib"
    subprocess.run(["clang","-dynamiclib",str(DEST/"paired.o"),"-o",str(shared)],check=True)
    fn=C.CDLL(str(shared)).paired_mark
    u8,u32,i32=C.c_uint8,C.c_uint32,C.c_int32
    fn.argtypes=[C.POINTER(u8),C.POINTER(u8),C.c_size_t,C.POINTER(u32),C.POINTER(u8),
                 C.POINTER(i32),C.POINTER(i32),C.c_size_t,C.c_size_t]
    fn.restype=None
    cases=comparisons=repeat=0
    for w in (1,2,3,4,5,6,7,8,11,13,15,16,17,31,32,33,47,64,65):
        for p in (2,3,5,13):
            primes=(u32*4)(2,p,17,31)
            logs=(u8*4)(11,173,253,249)
            for a in range(p):
                for b in range(p):
                    one=(i32*4)(-9999,a,14,0)
                    two=(i32*4)(-9999,b,14,30)
                    # A skipped entry deliberately has out-of-range root sentinels.
                    size=w+64
                    pos=(u8*(size+1))(*([193]*(size+1)))
                    neg=(u8*(size+1))(*([193]*(size+1)))
                    fn(pos,neg,w,primes,logs,one,two,1,4)
                    for j in range(w):
                        def wanted(x):
                            score=193
                            for h in (1,2,3):
                                score-=int(logs[h])*((x%primes[h]==one[h])+(x%primes[h]==two[h]))
                            return score%256
                        assert pos[j]==wanted(j) and neg[j]==wanted(-j-1)
                    assert pos[size]==193 and neg[size]==193
                    cases+=1;comparisons+=2*w;repeat+=a==b
    return dict(cases=cases,visible_bytes=comparisons,repeated_variable_pair=repeat)


def service(exe,cases,env=None):
    proc=subprocess.run([str(exe),"tifafull","1",str(RUST),str(A4)],env=dict(os.environ,**(env or {})),
           input="".join(c["n_hex"]+"\n" for c in cases),capture_output=True,text=True,timeout=90,check=True)
    setup,*rows,rss=proc.stdout.splitlines()
    assert setup.startswith("setup\t") and rss.startswith("rss\t")
    calls=0
    for c,line in zip(cases,rows,strict=True):
        r=line.split("\t")
        validate(r,c["factors"],int(c["max_exponent"]),int(c["n_hex"],16),"tifa")
        assert r[14]=="0"
        calls+=int(r[7])
    return calls,proc.stderr


def counts(stderr):
    rec=[line for line in stderr.splitlines() if line.startswith("PAIRS ")]
    assert len(rec)==1
    fields="pairs used discarded checked_bytes stock_chunks stock_short eligible_contexts".split()
    stats=dict(zip(fields,map(int,rec[0].split()[1:]),strict=True))
    assert stats["pairs"]==stats["used"]+stats["discarded"]
    return stats


def main():
    low=arithmetic()
    rows=[c for p in ("k","l") for c in inputs(p).values()]
    n,counters=service(CHECK,rows)
    v,log=service(SERVICE,rows)
    assert v==n and not log
    native=counts(counters)
    assert native["used"] and native["discarded"] and native["checked_bytes"]
    audit=dict(arithmetic=low,ordinary_inputs=len(rows),checked_and_production_vectors=2*len(rows),
               A4=2*n,native=native,binary=ident(SERVICE),check=ident(CHECK),unaltered_stock=ident(BINARY))
    (HERE/"paired_check.json").write_text(json.dumps(audit,indent=2)+"\n")
    print(json.dumps(audit,indent=2))


if __name__=="__main__":main()
