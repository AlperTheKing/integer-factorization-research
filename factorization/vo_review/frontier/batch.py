"""Batch throughput for the real selection methods on the fixed 130-bit panel."""
import argparse
import csv
import multiprocessing as mp
from pathlib import Path
import random
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"measure"))
from throughput import complete, init_worker


def main():
    ap=argparse.ArgumentParser()
    for flag in ("build","msiqs","a4","output"):
        ap.add_argument(flag,type=Path)
    args=ap.parse_args()
    with (HERE.parent/"measure/gate_inputs.tsv").open() as f:
        cases=[tuple(int(r[k]) for k in ("n","p","q"))
               for r in csv.DictReader(f,delimiter="\t") if r["bits"]=="130"]
    with (HERE.parent/"measure/first.tsv").open() as f:
        warm=int(next(csv.DictReader(f,delimiter="\t"))["n"])
    assert len(cases)==8 and all(n==p*q for n,p,q in cases)
    context=mp.get_context("spawn")
    pools={}
    try:
        for name in ("stock","credit","pairs","native","msiqs"):
            lib=args.msiqs if name=="msiqs" else args.build/(name+".dylib")
            for workers in (1,2):
                ready=context.Queue()
                pool=context.Pool(workers,init_worker,(name,lib,args.a4,warm,ready))
                pools[name,workers]=pool
                for _ in range(workers): ready.get(timeout=30)
        with args.output.open("w") as f:
            w=csv.writer(f,delimiter="\t",lineterminator="\n")
            w.writerow(["pass","slot","arm","workers","inputs","wall_ns"])
            for block in range(10):
                batch=list(cases)
                random.Random(91251+block).shuffle(batch)
                ns=[n for n,p,q in batch]
                expected=[(p,q) for n,p,q in batch]
                # Even-order balanced Latin square, each pair of distinct arms adjacent once.
                design=(0,1,9,2,8,3,7,4,6,5)
                for pos,offset in enumerate(design):
                    key=list(pools)[(offset+block)%len(pools)]
                    start=time.perf_counter_ns()
                    out=pools[key].map(complete,ns,chunksize=1)
                    elapsed=time.perf_counter_ns()-start
                    if out!=expected: raise ValueError("wrong reconstructed factors")
                    w.writerow([block,pos,*key,len(ns),elapsed])
    finally:
        for pool in pools.values(): pool.close()
        for pool in pools.values(): pool.join()


if __name__=="__main__": main()
