"""Matched comparison with native libraries on intact streams from two prespecified seeds."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import random
import statistics
import subprocess

from history_switch_study import WIDTHS, SEEDS, GRID_SHA, solve, verify
from hybrid_range_study import bench, table, write

METHODS=("general","sieve","hybrid","stock","curve","unbalanced","mainline","embedded","flint","pari")
DESIGN=(0,1,9,2,8,3,7,4,6,5)


def run(a, method, rows):
    if method in ("general","sieve","hybrid"):
        return verify(method,rows,solve(a,method,rows))
    data="".join(r["n_hex"]+"\n" for r in rows)
    native=a.dispatch if method=="embedded" else a.shape
    config=native/("route.cfg" if method=="embedded" else "direct.cfg")
    tuning=a.grid.parent if int(rows[0]["bits"])==96 else native/"empty"
    env=dict(os.environ, OMP_NUM_THREADS="1", RAYON_NUM_THREADS="1", TIFA_TUNING_DIR=str(tuning))
    result=subprocess.run([native/"runner",native,method,config],input=data,env=env,text=True,
                          capture_output=True,check=True,timeout=60)
    out=[]
    for line,r in zip(result.stdout.splitlines(),rows,strict=True):
        n,choice,p,q,fb,ns,*hit=line.split()
        assert (n,choice,p,q)==(r["n_hex"],method,r["p_hex"],r["q_hex"])
        assert int(n,16)==int(p,16)*int(q,16) and int(ns)>0 and fb in ("0","1")
        out.append(dict(n_hex=n,route=choice,p_hex=p,q_hex=q,fallback=int(fb),wall_ns=int(ns)))
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","measure"))
    for key in ("build","grid","shape","dispatch","panel","out"):
        parser.add_argument(key,type=lambda path:Path(path).resolve())
    a=parser.parse_args()
    assert bench.sha(a.grid)==GRID_SHA
    groups=defaultdict(list)
    for row in table(a.panel):
        if int(row["seed"]) in SEEDS[:2] and row["regime"] in ("balanced","mixed"):
            groups[int(row["bits"]),int(row["seed"]),row["regime"]].append(row)
    assert len(groups)==12 and all(len(v)==48 for v in groups.values())
    def dest(suffix): return a.out/("history_switch-peers-"+suffix)
    pins=dict(methods=METHODS,design=DESIGN,rounds=10,seeds=SEEDS[:2],
              selection="first two numerical seeds, both stable regimes, whole streams; secondary comparison",
              source=bench.sha(Path(__file__)),base=bench.sha(Path(__file__).with_name("history_switch_study.py")),
              panel=bench.sha(a.panel),grid=GRID_SHA,
              runners={k:bench.sha(getattr(a,k)/"runner") for k in ("shape","dispatch","build")},
              libraries={m:bench.sha((a.dispatch if m=="embedded" else a.build if m in ("general","sieve") else a.shape)/(m+".dylib"))
                         for m in METHODS if m!="hybrid"})
    if a.action=="freeze":
        a.out.mkdir()
        dest("freeze.json").write_text(json.dumps(pins,indent=2)+"\n")
        return
    assert json.loads(dest("freeze.json").read_text())==json.loads(json.dumps(pins))
    obs=[]; by=defaultdict(list)
    for rep in range(10):
        ordered=sorted(groups)
        random.Random(289427+rep).shuffle(ordered)
        for key in ordered:
            offset=sorted(groups).index(key)
            for slot,j in enumerate(DESIGN):
                method=METHODS[(j+rep+offset)%len(METHODS)]
                for result in run(a,method,groups[key]):
                    obs.append(dict(rep=rep,slot=slot,method=method,**result))
                    by[key,method,result["n_hex"]].append(int(result["wall_ns"]))
    write(dest("calls.tsv.gz"),obs)
    rows=[]
    for bits in [*WIDTHS,"all"]:
        for regime in ("balanced","mixed","both"):
            cell=[key for key in groups if bits in (key[0],"all") and regime in (key[2],"both")]
            means={}
            for method in METHODS:
                vals=[statistics.median(ts) for (key,m,n),ts in by.items() if key in cell and m==method]
                assert len(vals)==len(cell)*48
                means[method]=statistics.mean(vals)/1000
            for method in sorted(METHODS,key=means.get):
                rows.append(dict(bits=bits,regime=regime,method=method,inputs=len(cell)*48,
                                 us=round(means[method],3),method_div_hybrid=round(means[method]/means["hybrid"],6)))
    write(dest("summary.tsv"),rows)


if __name__=="__main__":main()
