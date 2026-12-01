import csv
import ctypes as c
import gzip
import math
from collections import Counter, defaultdict
from pathlib import Path
import sys
from build import HERE, inputs

sys.path.insert(0,str(HERE.parent.parent/"measure"))
from run import Solver


def integer(v):
    mask=(1<<64)-1
    storage=c.create_string_buffer(31)
    pair=(c.c_uint64*2).from_buffer(storage,(-c.addressof(storage))%16)
    pair[0],pair[1]=v&mask,(v>>64)&mask
    assert c.addressof(pair)%16==0
    return pair


def rounded(v):
    return math.floor(v+0.5) if v>=0 else math.ceil(v-0.5)


def audit(folder,out):
    library=c.CDLL(str((folder/"poly.dylib").resolve()))
    rust=library.geometry_bins
    rust.argtypes=[c.c_void_p]*4+[c.c_uint32,c.c_void_p,c.c_int32,c.c_uint32]
    rust.restype=None
    cases=defaultdict(dict)
    with gzip.open(HERE.parent/"truth/eligible.tsv.gz","rt") as f:
        for r in csv.DictReader(f,delimiter="\t"):
            cases[int(r["idx"]),int(r["ordinal"])][int(r["pos"])]=int(r["outside"])
    counts=defaultdict(Counter)
    with gzip.open(HERE.parent/"capture/polys.tsv.gz","rt") as f:
        for r in csv.DictReader(f,delimiter="\t"):
            idx,ord_,n,k,a,b,c0,m=(int(r[key]) for key in ("idx","ordinal","n","k","a","b","c","m"))
            w=2*m
            h=w//64
            assert h%2==0 and w==64*h and n.bit_length()==130
            lam=2.68078122578 if k<0 else 1.55536610615
            sign=1 if k<0 else -1
            shape=lam+sign/lam
            logh=0.5*math.log2(abs(k)*n)+math.log2(m*shape)
            cut=int(2**(logh-0.5))
            cap=7 if k<0 else 4
            old_bytes=bytes.fromhex(r["para"])
            raw=bytes.fromhex(r["raw"])
            old=old_bytes[::h]
            base=min(old)
            new=(c.c_ubyte*64)()
            rust(new,integer(a),integer(b),integer(c0),m,integer(cut),base,cap)
            for j,v in enumerate(new):
                x=-m+(j+0.5)*h
                q=max(1,abs(int(x)*(2*a*int(x)+2*b)+c0))
                naive=min(cap,max(0,rounded(logh-math.log2(q))))
                assert v==min(118,max(2,base+naive))
                t=-1+2*(j+0.5)/64
                ideal=abs(lam*t*t+sign/lam)/shape
                delta=min(7,max(0,rounded(-math.log2(max(ideal,0.08) if k>0 else ideal))))
                assert old[j]==base+delta and min(old)==old[0]
            counter=counts[idx]
            counter["polynomials"]+=1
            counter["bins"]+=64
            counter["different_bins"]+=sum(x!=y for x,y in zip(old,new))
            counter["raised_bins"]+=sum(x<y for x,y in zip(old,new))
            counter["lowered_bins"]+=sum(x>y for x,y in zip(old,new))
            cand=[i for i,v in enumerate(raw) if v>=128][:255]
            changed=[i for i,v in enumerate(raw) if ((v+new[i//h]-old[i//h])&255)>=128][:255]
            orig,alt=set(cand),set(changed)
            exact=cases[idx,ord_]
            for key,coords in (("old",orig),("new",alt),("gain",alt-orig),("loss",orig-alt)):
                counter[key+"_candidates"]+=len(coords)
                counter[key+"_full"]+=sum(exact.get(i)==1 for i in coords)
                counter[key+"_partial"]+=sum(exact.get(i,0)>1 for i in coords)
    fields=list(counts[0])
    with (out/"bins.tsv").open("w") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow(["idx",*fields])
        for i,cnt in sorted(counts.items()): w.writerow([i,*(cnt[k] for k in fields)])
    for mode in ("family","poly"):
        diag=Solver(mode, folder/f"{mode}_audit.dylib")
        regular=Solver(mode,folder/f"{mode}.dylib")
        try:
            for _,n,p,q in inputs():
                f,s=diag.factor(n,True)
                g,t=regular.factor(n,True)
                assert f==g and f in (p,q)
                assert tuple(getattr(s,k) for k,_ in s._fields_[:-3]) == tuple(
                    getattr(t,k) for k,_ in t._fields_[:-3])
        finally:
            diag.close()
            regular.close()
    print(f"checked {sum(v['bins'] for v in counts.values())} sampled midpoints and every update in 16 full audit calls")


if __name__=="__main__":
    audit(Path(sys.argv[1]),Path(sys.argv[2]))
