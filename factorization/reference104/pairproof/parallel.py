"""Measure throughput for several independent A4 cofactor checks at a fixed batch size."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
import random
import statistics
import subprocess
import time
from pathlib import Path
from study import read, write


def job(runner, env, cases):
    data="".join(r["n_hex"]+"\n" for r in cases)
    proc=subprocess.run([runner],input=data,text=True,env=env,capture_output=True,check=True)
    assert not proc.stderr
    for r,line in zip(cases,proc.stdout.splitlines(),strict=True):
        mode,n,p,q,ns,cpu,ps,qs=line.split()
        assert (mode,n,p,q,ps)==("a4",r["n_hex"],r["p_hex"],r["q_hex"],"1")
        assert qs in ("1","2") and int(ns)>0 and int(cpu)>0


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("out","runner","a4"):
        parser.add_argument(key,type=lambda s:Path(s).resolve())
    a=parser.parse_args()
    env=dict(os.environ,A4PAIR_LIB=str(a.a4),OMP_NUM_THREADS="1")
    sample=[r for r in read(a.out/"wide-inputs.tsv") if int(r["idx"]) in range(8)
            and int(r["bits"]) in (512,1024,2048,4096)]
    assert len(sample)==32
    result=[]
    for rep in range(6):
        batch=random.Random(739071+rep).sample(sample,len(sample))
        for workers in ((1,4) if rep%2==0 else (4,1)):
            start=time.perf_counter_ns()
            with ThreadPoolExecutor(max_workers=workers) as pool:
                tasks=[pool.submit(job,a.runner,env,batch[i::workers]) for i in range(workers)]
                for task in tasks:
                    task.result()
            elapsed=time.perf_counter_ns()-start
            result.append(dict(rep=rep,workers=workers,inputs=len(batch),wall_ns=elapsed))
    write(a.out/"parallel.tsv",result[0].keys(),result)
    for k in (1,4):
        ns=statistics.median(r["wall_ns"] for r in result if r["workers"]==k)
        print(f"{k} processes: {len(sample)*1e9/ns:.3f} products/s")
