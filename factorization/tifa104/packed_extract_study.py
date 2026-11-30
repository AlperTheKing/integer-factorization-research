"""Two frozen, paired 0.5.2 extraction studies plus exact native row counts."""
import argparse
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

import bench
from ext_study import payload
from fill_runs_study import batch_measure, certify_panel, verify_output
from joint_holdout import GRID_SHA
from tune_study import measure, medians, paired

HERE = Path(__file__).resolve().parent
PANELS = {"a":(483631,483647),"b":(483653,483671)}
ARMS = ("stock","combined","packed64","packed128")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("freeze","measure","trace","parallel","summary"))
    for s in ("build","grid","pari","prefix"):
        cli.add_argument(s,type=lambda v:Path(v).resolve())
    a = cli.parse_args()
    def out(s):
        return Path(str(a.prefix)+"-"+s)
    def exe(arm,hint):
        return a.build/f"{arm}-{hint}"
    assert bench.sha(a.grid)==GRID_SHA and a.grid.name=="siqs.tuning"
    hints = ("default","balanced")
    names = [exe(arm,h) for h in hints for arm in ARMS]
    files = [Path(__file__),HERE/"packed_extract.rs",HERE/"packed_extract_build.py",HERE/"packed_extract_test.c",
             HERE/"bench.py",HERE/"tune_study.py",HERE/"fill_runs_study.py"]
    freeze = dict(seeds={k:list(v) for k,v in PANELS.items()},arms=ARMS,
                  primary="complete combined / packed64 and combined / packed128 in default mode on both panels",
                  secondary="corresponding balanced mode and stock 0.5.2 controls",
                  orders="four rotations and four reverse rotations in each panel and policy",
                  source={p.name:bench.sha(p) for p in files},grid=GRID_SHA,
                  executables={p.name:bench.sha(p) for p in names},pari=bench.sha(a.pari))
    if a.action=="freeze":
        with out("freeze.json").open("x") as f:
            json.dump(freeze,f,indent=2)
            f.write("\n")
        for k,seeds in PANELS.items():
            certify_panel(a,out(k+"-inputs.tsv"),seeds,"packed_extract-"+k+"-inputs.tsv")
        return
    assert json.loads(out("freeze.json").read_text())==json.loads(json.dumps(freeze))
    panels = {k:bench.read_panel(out(k+"-inputs.tsv")) for k in PANELS}
    assert len({r["n_hex"] for rows in panels.values() for r in rows})==264
    env = dict(os.environ,TIFA_TUNING_DIR=str(a.grid.parent), OMP_NUM_THREADS="1")
    if a.action=="measure":
        calls, totals = [], []
        for k,rows in panels.items():
            for hint in hints if k=="a" else hints[::-1]:
                order = ARMS if k=="a" else ARMS[::-1]
                cases,runs = measure(rows,{arm:(exe(arm,hint),a.grid) for arm in order},hint)
                calls.extend((k,*r) for r in cases)
                totals.extend((k,*r) for r in runs)
        assert len(calls)==16896 and not any(r[-2] for r in totals)
        with gzip.open(out("cases.tsv.gz"),"xt") as f:
            w=csv.writer(f,delimiter="\t",lineterminator="\n")
            w.writerow("panel policy round slot arm seed id bits fallback wall_ns cpu_ns".split())
            w.writerows(calls)
        bench.write_table(out("runs.tsv"),"panel policy round slot arm n fallback process_wall_ns",totals)
    if a.action=="trace":
        events=[]
        for k,rows in panels.items():
            for hint in hints:
                first = None
                for arm in ARMS[2:]:
                    p = subprocess.run([exe("trace-"+arm,hint)],input=payload(rows).encode(),capture_output=True,
                                       env=env,timeout=90,check=True)
                    verify_output(rows,p)
                    current=[]
                    for line in p.stderr.decode().splitlines():
                        tag,n,*counts = line.split("\t")
                        assert tag=="PX" and len(counts)==5
                        current.append((n,*map(int,counts)))
                    if first is None:
                        first=current
                    else:
                        assert [v[:4] for v in first]==[v[:4] for v in current]
                        assert [v[-1] for v in first]==[v[-1] for v in current]
                        events.extend((k,hint,*u[:4],u[4],v[4],u[-1]) for u,v in zip(first,current,strict=True))
        bench.write_table(out("events.tsv"),"panel policy n_hex base kx native_ky packed64_ky packed128_ky word_count",events)
    if a.action=="parallel":
        batches=[]
        for k,rows in panels.items():
            for hint in hints if k=="a" else hints[::-1]:
                times=batch_measure(rows,{arm:exe(arm,hint) for arm in ARMS},env)
                batches.extend((k,hint,*r) for r in times)
        bench.write_table(out("batches.tsv"),"panel policy round slot arm workers verified elapsed_ns",batches)
    if a.action=="summary":
        with gzip.open(out("cases.tsv.gz"),"rt") as f:
            calls=list(csv.DictReader(f,delimiter="\t"))
        summary=[]
        for k in PANELS:
            for hint in hints:
                chosen=[v for v in calls if v["panel"]==k and v["policy"]==hint]
                assert len(chosen)==4224
                vals=medians([(hint,v["round"],v["slot"],v["arm"],v["seed"],v["id"],int(v["bits"]),
                               int(v["fallback"]),int(v["wall_ns"]),int(v["cpu_ns"])) for v in chosen])
                for x,y in (("combined","packed64"),("combined","packed128"),("packed64","packed128"),
                            ("stock","combined"),("stock","packed64"),("stock","packed128")):
                    summary.extend(paired(k,hint,x,y,vals))
        bench.write_table(out("summary.tsv"),"panel policy bits n baseline candidate baseline_us candidate_us ratio lo95 hi95 wins",summary)


if __name__=="__main__":
    main()
