"""One-worker benchmark restricted to the eight labelled 130-bit cases."""
import argparse
import csv
import ctypes as c
from pathlib import Path
import random
import statistics
import sys
import tempfile
import time
from build import HERE, build, inputs
from check import audit

sys.path.insert(0,str(HERE.parent.parent/"measure"))
from run import Solver,bind,MASK,COUNTS
from summarize import ratio_interval

ARMS=("stock","family","poly","msiqs")
ORDERS=((0,1,3,2),(1,2,0,3),(2,3,1,0),(3,0,2,1))


def read_timings(result, names=ARMS):
    with (result/"calls.tsv").open() as f:
        rows=list(csv.DictReader(f,delimiter="\t"))
    assert len(rows)==256
    per={}
    for name in names:
        for idx in range(8):
            r=[x for x in rows if x["arm"]==name and int(x["idx"])==idx]
            assert len(r)==8 and {int(x["rep"]) for x in r}==set(range(8))
            assert all(sum(int(x["slot"])==s for x in r)==2 for s in range(4))
            assert all(x["a4_p"] in ("1","2") and x["a4_q"] in ("1","2") for x in r)
            per[name,idx]=statistics.median(int(x["complete_ns"])/1e6 for x in r)
    base=[per["stock",i] for i in range(8)]
    with (result/"summary.tsv").open("w") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("arm inputs mean_complete_ms stock_over_arm ci025 ci975 wins_vs_stock".split())
        for name in names:
            t=[per[name,i] for i in range(8)]
            lo,hi=ratio_interval(base,t,820733)
            vals=[statistics.mean(t),sum(base)/sum(t),lo,hi]
            w.writerow([name,len(t),*(f"{v:.6f}" for v in vals),sum(x<y for x,y in zip(t,base))])


def measure(folder,msiqs,a4_path,out,names=ARMS):
    farms=[Solver(n,msiqs if n=="msiqs" else folder/(n+".dylib")) for n in names]
    cases=inputs()
    assert len(cases)==8 and all(n==p*q and n.bit_length()==130 for _,n,p,q in cases)
    a4=bind(c.CDLL(str(a4_path.resolve())),"a4pair_verdict",[c.c_uint64,c.c_uint64],c.c_int)
    try:
        with (out/"work.tsv").open("w") as f:
            w=csv.writer(f,delimiter="\t",lineterminator="\n")
            w.writerow(["idx","arm",*COUNTS])
            for idx,n,p,q in cases:
                for arm in farms:
                    a,s=arm.factor(n,True)
                    assert a in (p,q)
                    if s is not None:w.writerow([idx,arm.name,*(getattr(s,k) for k in COUNTS)])
        with (out/"calls.tsv").open("w") as f:
            w=csv.writer(f,delimiter="\t",lineterminator="\n")
            w.writerow("idx rep slot arm n p q a4_p a4_q extraction_ns complete_ns".split())
            for rep in range(8):
                ordered=cases[:]
                random.Random(182074+rep).shuffle(ordered)
                for idx,n,p,q in ordered:
                    for slot,j in enumerate(ORDERS[(idx+rep)%4]):
                        arm=farms[j]
                        t0=time.perf_counter_ns()
                        a,_=arm.factor(n,False)
                        t1=time.perf_counter_ns()
                        if not 1<a<n:raise ValueError("no factor")
                        b,r=divmod(n,a)
                        if r or n!=a*b:raise ValueError("bad reconstruction")
                        a,b=sorted((a,b))
                        va,vb=a4(a>>64,a&MASK),a4(b>>64,b&MASK)
                        if va not in (1,2) or vb not in (1,2):raise ValueError("A4 rejected")
                        t2=time.perf_counter_ns()
                        if (a,b)!=(p,q):raise ValueError("labels")
                        w.writerow([idx,rep,slot,arm.name,n,a,b,va,vb,t1-t0,t2-t0])
    finally:
        for arm in farms:arm.close()
    read_timings(out,names)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("src",type=Path)
    parser.add_argument("msiqs",type=Path)
    parser.add_argument("a4",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as temp:
        folder=Path(temp)
        build(args.src,folder)
        audit(folder,args.out)
        measure(folder,args.msiqs,args.a4,args.out)
