"""Charge complete process startup to one input; run after resident measurements."""
from pathlib import Path
import random
import subprocess
import os
import statistics
import time
from collections import defaultdict

from residue_bench import DRIVER, LIB, RUST, A4, METHODS, HERE, SEEDS
from study import freeze, read_rows, save_rows, sha


def main():
    paths=[HERE/"residue_pins.json",HERE/"residue_cold.py",HERE/"residue_cold.md",
           DRIVER,LIB,RUST,A4,*(HERE/f"{p}_inputs.tsv.gz" for p in SEEDS)]
    pins={p.name:sha(p.read_bytes()) for p in paths}
    freeze(HERE/"cold_pins.json",pins)
    rows=[]
    cases=[c for name in SEEDS for c in read_rows(HERE/f"{name}_inputs.tsv.gz")
           if c["role"]=="formal" and int(c["cell"]) in (1,3) and c["id"].endswith("-0")]
    assert len(cases)==28
    for rotation in range(3):
        jobs=[(case,method) for case in cases for method in METHODS]
        random.Random(f"cold-power-witness/{rotation}").shuffle(jobs)
        for case,method in jobs:
            cmd=[str(DRIVER),method,"1",str(RUST),str(A4)]
            data=case["n_hex"]+"\n"
            env={**os.environ,"RESIDUE_LIB":str(LIB)}
            start=time.perf_counter_ns()
            proc=subprocess.run(cmd,input=data,text=True,capture_output=True,env=env,check=True,timeout=180)
            elapsed=time.perf_counter_ns()-start
            a,b,c=proc.stdout.splitlines()
            s,setup,initial=a.split("\t"); tag,peak=c.split("\t")
            z=b.split("\t")
            assert (s,tag,z[0],z[8])==("setup","rss","row",case["factors"])
            assert int(z[7])==len(case["factors"].split(","))
            rows.append(dict(id=case["id"],family=case["family"],method=method,rotation=rotation,
                external_ns=elapsed,setup_ns=setup,internal_ns=z[1],peak_rss=peak,a4_calls=z[7],
                output_sha256=sha(z[8].encode())))
        print("cold rotation",rotation+1,flush=True)
    save_rows(HERE/"cold_calls.tsv.gz",rows)
    by_id=defaultdict(list)
    for r in rows:
        by_id[r["family"],r["id"],r["method"]].append(r)
    summary=[]
    for family in sorted({r["family"] for r in rows}):
        for method in METHODS:
            groups=[xs for (f,i,m),xs in by_id.items() if f==family and m==method]
            r=dict(family=family,method=method,n=len(groups))
            assert len(groups)==4 and all(len(xs)==3 for xs in groups)
            for metric in ("external","setup","internal"):
                r[metric+"_ms"]=round(statistics.mean(statistics.median(int(x[metric+"_ns"]) for x in xs)
                                           for xs in groups)/1e6,6)
            r["peak_MiB"]=round(max(int(x["peak_rss"]) for xs in groups for x in xs)/2**20,5)
            summary.append(r)
    save_rows(HERE/"cold_summary.tsv",summary)


if __name__=="__main__":
    main()
