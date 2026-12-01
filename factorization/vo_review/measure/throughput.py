"""Time a batch of eight already labelled inputs using one or two resident processes."""
import argparse
import atexit
import csv
import multiprocessing as mp
from pathlib import Path
import random
import sys
import time
import ctypes as c
from run import Solver,bind,MASK

HERE = Path(__file__).resolve().parent


def init_worker(name,library,a4path,warm,ready):
    global solver, a4
    solver=Solver(name,library)
    atexit.register(solver.close)
    a4=bind(c.CDLL(str(a4path.resolve())),"a4pair_verdict",[c.c_uint64,c.c_uint64],c.c_int)
    complete(warm)
    ready.put(True)


def complete(n):
    a,_=solver.factor(n,False)
    if not 1<a<n: raise ValueError((n,a))
    b,r=divmod(n,a)
    if r or a*b!=n: raise ValueError("reconstruction")
    a,b=sorted((a,b))
    if b.bit_length()>128: raise ValueError("A4 input range")
    if a4(a>>64,a&MASK) not in (1,2) or a4(b>>64,b&MASK) not in (1,2):
        raise ValueError("A4 failed")
    return a,b


def main():
    ap=argparse.ArgumentParser()
    for arg in ("base","msiqs","a4"): ap.add_argument(arg,type=Path)
    args=ap.parse_args()
    with (HERE/"gate_inputs.tsv").open() as f:
        cases=[tuple(map(int,r)) for r in list(csv.reader(f,delimiter="\t"))[1:]]
    with (HERE/"first.tsv").open() as f:
        warm=int(next(csv.DictReader(f,delimiter="\t"))["n"])
    ctx=mp.get_context("spawn")
    w=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    w.writerow(("rep","arm","workers","bits","inputs","wall_ns"))
    pools={}
    try:
        for name,path in (("base",args.base),("msiqs",args.msiqs)):
            for workers in (1,2):
                ready=ctx.Queue()
                pool=ctx.Pool(workers,init_worker,(name,path,args.a4,warm,ready))
                pools[name,workers]=pool
                for _ in range(workers): ready.get(timeout=60)
        for rep in range(4):
            for bits in (130,160,200):
                rows=[row for row in cases if row[0]==bits]
                random.Random(65927+rep+bits).shuffle(rows)
                ns=[r[2] for r in rows]
                keys=list(pools)
                shift=(rep+bits//10)%4
                for name,workers in keys[shift:]+keys[:shift]:
                    start=time.perf_counter_ns()
                    out=pools[name,workers].map(complete,ns,chunksize=1)
                    end=time.perf_counter_ns()
                    if out!=[r[3:] for r in rows]: raise ValueError("factor labels")
                    w.writerow((rep,name,workers,bits,len(rows),end-start))
                sys.stdout.flush()
    finally:
        for pool in pools.values(): pool.close()
        for pool in pools.values(): pool.join()


if __name__=="__main__": main()
