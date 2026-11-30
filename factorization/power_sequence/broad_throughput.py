"""Compare independent input throughput with one native thread per resident process."""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import random
import statistics
import subprocess
import time

from run import HERE, DRIVER, RUST, A4, IMAGE, BRENT, read_rows, save_rows, freeze, sha

BROAD = Path("/private/tmp/factor-power-sequence/libbroad.dylib")
SEQUENCE = BROAD.with_name("libbroad_sequence.dylib")
ARMS = {
    "cheap": ("res1", BROAD), "full": ("res2", BROAD),
    "cheap-brent": ("res1", SEQUENCE), "full-brent": ("res2", SEQUENCE),
    "layered": ("resimage", SEQUENCE), "brent": ("res1", BRENT),
    "image-brent": ("res1", SEQUENCE.with_name("libsequence.dylib")),
    "tree": ("trial", IMAGE), "pari": ("parifull", IMAGE),
}


def validated(line, case, method):
    tag,wall,cpu,stage,factor,a4,e,calls,vec,attempt,hx,probe,jobs=line.rstrip("\n").split("\t")
    expected_search = method!="pari" and int(case["bits"])>=192 and int(case["max_exponent"])==1
    assert tag=="row" and vec==case["factors"] and int(calls)==(len(vec.split(",")) if vec else 0)
    assert int(wall)>0 and int(attempt)==int(expected_search)
    assert int(e)==(1 if method=="pari" else int(case["max_exponent"]))
    d=int(hx,16)
    if d:
        n=int(case["n_hex"],16)
        assert expected_search and 1<d<n and n%d==0 and int(jobs)>0
    else:
        assert int(jobs)==0
    return int(cpu),int(calls)


def warm_worker(p,warm,method):
    tag,ns,initial=p.stdout.readline().strip().split("\t")
    assert tag=="setup"
    for case in warm:
        p.stdin.write(case["n_hex"]+"\n")
        p.stdin.flush()
        validated(p.stdout.readline(),case,method)
    return int(ns)


def run(method,workers,seed,warm,formal):
    token,lib=ARMS[method]
    cmd=[str(DRIVER),token,"1",str(RUST),str(A4)]
    env={**os.environ,"RESIDUE_LIB":str(lib),"PROBE_ROTATION_SEED":str(seed),
         "SEQUENCE_IMAGE_LIB":str(IMAGE),"SEQUENCE_BRENT_LIB":str(BRENT),
         "SEQUENCE_BROAD_LIB":str(BROAD)}
    shards=[formal[i::workers] for i in range(workers)]
    streams=["".join(c["n_hex"]+"\n" for c in group) for group in shards]
    children=[]
    try:
        start=time.perf_counter_ns()
        for _ in range(workers):
            children.append(subprocess.Popen(cmd,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,text=True,bufsize=1))
        pool=ThreadPoolExecutor(max_workers=workers)
        try:
            futures=[pool.submit(warm_worker,p,warm[i::workers],method) for i,p in enumerate(children)]
            setups=[f.result(timeout=300) for f in futures]
            ready=time.perf_counter_ns()
            futures=[pool.submit(p.communicate,data,timeout=300) for p,data in zip(children,streams,strict=True)]
            responses=[f.result(timeout=310) for f in futures]
            end=time.perf_counter_ns()
        finally:
            # An unresponsive warm worker may block in readline. Release its
            # pipe before waiting for the Python worker threads to exit.
            for p in children:
                if p.poll() is None:
                    p.kill()
            pool.shutdown(wait=True)
        cpu=checks=peak_sum=0
        for p,(out,err),cases in zip(children,responses,shards,strict=True):
            if p.returncode:
                raise RuntimeError(f"{method} exited with {p.returncode}: {err}")
            assert not err
            *rows,last=out.splitlines()
            tag,peak=last.split("\t")
            assert tag=="rss"
            peak_sum+=int(peak)
            for row,c in zip(rows,cases,strict=True):
                cputime,calls=validated(row,c,method)
                cpu+=cputime;checks+=calls
        return dict(workers=workers,method=method,inputs=len(formal),batch_ns=end-ready,
                    products_s=round(len(formal)*1e9/(end-ready),6),sum_call_cpu_ns=cpu,
                    launches_and_warmups_ns=ready-start,slowest_native_setup_ns=max(setups),
                    sum_worker_peak_bytes=peak_sum,A4_calls=checks)
    finally:
        for p in children:
            if p.poll() is None:
                p.kill()
            p.wait()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--inputs",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True,help="directory for the manifests and measured results")
    ap.add_argument("--methods",nargs="+",choices=ARMS,default=["full-brent","layered","image-brent","brent"])
    ap.add_argument("--workers",nargs="+",type=int,default=[1,2,4])
    ap.add_argument("--rotations",type=int,default=3)
    ap.add_argument("--seed",type=int,default=2883467)
    a=ap.parse_args()
    if a.rotations<1 or 1 not in a.workers or min(a.workers)<1 or len(set(a.workers))!=len(a.workers):
        ap.error("positive rotations and distinct worker counts including one are required")
    if len(set(a.methods))!=len(a.methods):
        ap.error("each method must appear once")
    cases=read_rows(a.inputs)
    if len({c["n_hex"] for c in cases})!=len(cases):
        ap.error("throughput inputs must be distinct")
    groups=Counter(r["role"] for r in cases)
    if set(groups)!={"warm","formal"} or min(groups.values())<max(a.workers):
        ap.error("need at least one distinct warm and formal input per worker")
    a.out.mkdir(parents=True,exist_ok=True)
    files={a.inputs.resolve(),Path(__file__).resolve(),DRIVER,RUST,A4,IMAGE,BRENT,BROAD,
           *(ARMS[m][1] for m in a.methods)}
    key=dict(files={str(p):sha(p.read_bytes()) for p in sorted(files)},inputs=str(a.inputs.resolve()),
             workers=a.workers,methods=a.methods,rotations=a.rotations,seed=a.seed)
    freeze(a.out/"batch_pins.json",key)
    rows=[]
    for rot in range(a.rotations):
        rng=random.Random(f"independent-batch/{a.seed}/{rot}")
        warm,formal=([r for r in cases if r["role"]==kind] for kind in ("warm","formal"))
        rng.shuffle(warm);rng.shuffle(formal)
        roster=[(m,w) for m in a.methods for w in a.workers]
        rng.shuffle(roster)
        for slot,(m,w) in enumerate(roster):
            r=run(m,w,a.seed+5689*rot,warm,formal)
            rows.append(dict(rotation=rot,slot=slot,**r))
        save_rows(a.out/"batch_rotations.tsv",rows)
        print("batch rotation",rot+1,flush=True)
    series=defaultdict(list)
    for row in rows:series[row["method"],row["workers"]].append(row)
    summary=[]
    for (method,workers),rs in series.items():
        def median(field):
            return statistics.median(r[field] for r in rs)
        wall=median("batch_ns")
        baseline=statistics.median(r["batch_ns"] for r in series[method,1])
        summary.append(dict(method=method,workers=workers,inputs=groups["formal"],median_batch_ms=round(wall/1e6,6),
                       median_products_s=round(groups["formal"]*1e9/wall,6),scaling=round(baseline/wall,6),
                       median_sum_cpu_ms=round(median("sum_call_cpu_ns")/1e6,6),
                       max_sum_worker_peak_MiB=round(max(r["sum_worker_peak_bytes"] for r in rs)/2**20,5)))
    save_rows(a.out/"batch_summary.tsv",sorted(summary,key=lambda r:(r["method"],r["workers"])))


if __name__=="__main__":main()
