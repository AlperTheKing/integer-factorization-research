"""Time six independent single-threaded services on one pass over the tuned holdout."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

import bench


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for field in ("stock_default","stock_balanced","fast_default","fast_balanced","tables","freeze","panel","out"):
        p.add_argument(field,type=Path)
    a = p.parse_args()
    frozen = json.loads(a.freeze.read_text())
    selected = set(frozen["selected"].values())
    tables = {name: a.tables / name / "siqs.tuning" for name in selected}
    if a.tables.is_file() and len(selected) == 1:
        name, = selected
        tables[name] = a.tables
    if any(path.name != "siqs.tuning" for path in tables.values()):
        raise ValueError("native tuning files must be named siqs.tuning")
    programs = {name:getattr(a,name).resolve() for name in ("stock_default","fast_default","stock_balanced","fast_balanced")}
    for name,path in (programs|tables).items():
        if bench.sha(path) != frozen["sha256"][name]:
            raise ValueError(f"wrong hash for {name}")
    if a.out.exists():
        raise FileExistsError(a.out)
    here = Path(__file__).resolve().parent
    if bench.sha(a.panel) != bench.sha(here/"tune-inputs.tsv"):
        raise ValueError("wrong panel")
    panel = bench.read_panel(a.panel)
    configs = tuple(programs)
    rotations = [configs[i:] + configs[:i] for i in range(4)]
    rounds = rotations + [order[::-1] for order in rotations]
    records=[]
    with tempfile.TemporaryDirectory() as work:
        for rep, order in enumerate(rounds):
            data = panel[::-1] if rep%2 else panel[:]
            shift=(47*rep)%len(data)
            data=data[shift:]+data[:shift]
            shards=[data[j::6] for j in range(6)]
            paths=[Path(work)/f"{j}.tsv" for j in range(6)]
            for path,rows in zip(paths,shards,strict=True):
                with path.open("w") as src:
                    w=csv.DictWriter(src,fieldnames=bench.FIELDS,delimiter="\t",lineterminator="\n")
                    w.writeheader()
                    w.writerows(rows)
            for slot,name in enumerate(order):
                policy = name.split("_", 1)[1]
                directory = tables[frozen["selected"][policy]].resolve().parent
                env = dict(os.environ, OMP_NUM_THREADS="1", TIFA_TUNING_DIR=str(directory))
                def run(path):
                    with path.open("rb") as src:
                        return subprocess.run([programs[name]],stdin=src,capture_output=True,
                                              check=True,timeout=90,cwd=work,env=env)
                start=time.monotonic_ns()
                with ThreadPoolExecutor(max_workers=6) as pool:
                    results=list(pool.map(run,paths))
                elapsed=time.monotonic_ns()-start
                fallbacks=0
                digest=hashlib.sha256()
                for proc,rows in zip(results,shards,strict=True):
                    if proc.stderr:
                        raise ValueError(proc.stderr.decode())
                    got=csv.DictReader(io.StringIO(proc.stdout.decode("ascii")),delimiter="\t")
                    for r,exp in zip(got,rows,strict=True):
                        if r["method"]!="tifa" or any(r[k]!=exp[k] for k in bench.FIELDS):
                            raise ValueError((name,exp,r))
                        n,p1,p2=(int(r[k],16) for k in ("n_hex","p_hex","q_hex"))
                        if not 1<p1<p2 or p1*p2!=n or r["fallback"] not in ("0","1"):
                            raise ValueError("invalid factored result")
                        fallbacks+=int(r["fallback"])
                        digest.update(("\t".join(r[k] for k in bench.FIELDS)+"\n").encode())
                records.append([rep,slot,name,6,132,fallbacks,elapsed,f"{132e9/elapsed:.3f}",digest.hexdigest()])
    bench.write_table(a.out,"round order engine workers verified fallbacks batch_wall_ns inputs_s label_sha256",records)


if __name__=="__main__":
    main()
