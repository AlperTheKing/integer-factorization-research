import argparse
import csv
import ctypes as ct
from pathlib import Path
import random
from statistics import mean,median
import time

from build import build,HERE
from capture import input_rows
from run import Solver, bind, COUNTS, MASK

ARMS=("stock","shift","credit","native","msiqs")
ROW=(0,1,4,2,3)


def open_solvers(names,args):
    return {name:Solver(name,args.msiqs if name=="msiqs" else args.build/(name+".dylib"))
            for name in names}


def audited(args):
    solvers=open_solvers((*ARMS,"audit"),args)
    checker=solvers["audit"]
    reset=bind(checker.lib,"reset_credit",[],None)
    read=bind(checker.lib,"read_credit",[ct.POINTER(ct.c_uint64)],None)
    try:
        with (args.out/"work.tsv").open("w") as f:
            w=csv.writer(f,delimiter="\t",lineterminator="\n")
            w.writerow(["idx","arm",*COUNTS,"audited_positions","with_new_credit","audited_candidates",
                        "candidates_with_new_credit"])
            for idx,n,p,q,expected in input_rows():
                baseline=None
                for name,solver in solvers.items():
                    checks=["NA"]*4
                    if name=="audit":reset()
                    a,s=solver.factor(n,True)
                    assert a in (p,q)
                    if s is None:continue
                    counts=tuple(getattr(s,k) for k in COUNTS)
                    if name in ("stock","native"):assert counts==expected
                    if name=="credit":baseline=counts
                    if name=="audit":
                        assert counts==baseline
                        buf=(ct.c_uint64*4)()
                        read(buf)
                        checks=list(buf)
                        assert checks[0]==4*2*s.M and 0<checks[1]<=checks[0] and 0<checks[3]<=checks[2]
                    w.writerow([idx,name,*counts,*checks])
    finally:
        for solver in solvers.values():solver.close()


def timed(args):
    labels=input_rows()
    solvers=open_solvers(ARMS,args)
    a4=bind(ct.CDLL(str(args.a4.resolve())),"a4pair_verdict",[ct.c_uint64,ct.c_uint64],ct.c_int)
    try:
        for _,n,p,q,_ in labels:
            for solver in solvers.values():
                a,_=solver.factor(n,False)
                assert a in (p,q) and all(a4(v>>64,v&MASK) in (1,2) for v in (p,q))
        with (args.out/"times.tsv").open("w") as f:
            writer=csv.writer(f,delimiter="\t",lineterminator="\n")
            writer.writerow(["idx","pass","slot","arm","p","q","a4_p","a4_q","extract_ns","complete_ns"])
            for rep in range(10):
                order=list(labels)
                random.Random(912317+rep).shuffle(order)
                for idx,n,p,q,_ in order:
                    design=(rep+idx)%10
                    offsets=ROW if design<5 else reversed(ROW)
                    for slot,off in enumerate(offsets):
                        arm=ARMS[(design%5+off)%5]
                        now=time.perf_counter_ns()
                        a,_=solvers[arm].factor(n,False)
                        extracted=time.perf_counter_ns()
                        if not 1<a<n: raise ValueError("bad divisor")
                        b,r=divmod(n,a)
                        a,b=sorted((a,b))
                        if r or a*b!=n: raise ValueError("bad product")
                        va,vb=a4(a>>64,a&MASK),a4(b>>64,b&MASK)
                        if va not in (1,2) or vb not in (1,2): raise ValueError("A4 rejected")
                        done=time.perf_counter_ns()
                        assert (a,b)==(p,q)
                        writer.writerow([idx,rep,slot,arm,a,b,va,vb,extracted-now,done-now])
    finally:
        for solver in solvers.values():solver.close()


def summarize(out):
    with (out/"times.tsv").open() as f:
        rows=list(csv.DictReader(f,delimiter="\t"))
    assert len(rows)==8*5*10
    pairs={}
    for i in range(8):
        keyed=[r for r in rows if int(r["idx"])==i]
        for name in ARMS:
            cells=[r for r in keyed if r["arm"]==name]
            assert sorted(int(r["pass"]) for r in cells)==list(range(10))
            assert sorted(int(r["slot"]) for r in cells)==sorted(list(range(5))*2)
            pairs[i,name]=median(int(r["complete_ns"]) for r in cells)/1e6
        within={}
        for rep in range(10):
            o=[r["arm"] for r in sorted((r for r in keyed if int(r["pass"])==rep),
                                           key=lambda r:int(r["slot"]))]
            for a,b in zip(o,o[1:]):within[a,b]=within.get((a,b),0)+1
        assert len(within)==20 and set(within.values())=={2}
    with (out/"summary.tsv").open("w") as f:
        w=csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow(["arm","inputs","complete_ms","ratio_to_stock","paired_ci025","paired_ci975","wins_over_stock"])
        stock=[pairs[i,"stock"] for i in range(8)]
        for arm in ARMS:
            values=[pairs[i,arm] for i in range(8)]
            rng=random.Random(232059)
            boots=[]
            for _ in range(10000):
                ix=rng.choices(range(8),k=8)
                boots.append(sum(values[i] for i in ix)/sum(stock[i] for i in ix))
            boots.sort()
            w.writerow([arm,8,f"{mean(values):.6f}",f"{sum(values)/sum(stock):.5f}",
                        f"{boots[249]:.5f}",f"{boots[9749]:.5f}",sum(a<b for a,b in zip(values,stock))])


if __name__=="__main__":
    if not __debug__:raise RuntimeError("run with validation enabled")
    parser=argparse.ArgumentParser()
    parser.add_argument("task",choices=("build","audit","time","summarize"))
    parser.add_argument("--source",type=Path)
    parser.add_argument("--build",type=Path)
    parser.add_argument("--msiqs",type=Path)
    parser.add_argument("--a4",type=Path)
    parser.add_argument("--out",type=Path,default=HERE)
    a=parser.parse_args()
    if a.task=="build":
        a.build.mkdir(parents=True,exist_ok=True)
        build(a.source.resolve(),a.build)
    elif a.task=="audit":audited(a)
    elif a.task=="time":timed(a);summarize(a.out)
    else:summarize(a.out)
