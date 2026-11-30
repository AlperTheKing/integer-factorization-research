"""Test the first upstream automatic ECM curve followed by general TIFA on a miss."""
import argparse
import collections
import csv
import gzip
import json
import os
from pathlib import Path
from unittest.mock import patch

from rustlib_prefix_study import HERE, GRID_SHA, bench, run, tune_study

SEEDS = (443541,443557)
ORDERS = ((0,1),(1,0))*4


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("build","grid","pari","out"):
        cli.add_argument(name,type=lambda p:Path(p).resolve())
    a = cli.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    binary = a.build/"service"
    meta = json.loads((a.build/"build.json").read_text())
    assert meta["hashes"]["prefix"] == bench.sha(HERE/"rustlib_prefix_curve.rs")
    assert meta["hashes"]["service"] == bench.sha(binary) and bench.sha(a.grid) == GRID_SHA
    env = dict(os.environ,TIFA_TUNING_DIR=str(a.grid.parent),OMP_NUM_THREADS="1",RAYON_NUM_THREADS="1")
    prefix = "rustlib_prefix_curve-"
    freeze = dict(seeds=SEEDS,orders=ORDERS,first_curve="Yamaquasi ecm(n,1,200,7700,fresh silent preferences,None)",
                  policy="one thread, general TIFA after a miss",criterion="positive complete mean time saving versus direct combined",
                  widths="4 certified products per bit 72 through 104",builder=meta,grid_sha256=bench.sha(a.grid),
                  schedule_sha256=bench.sha(Path(__file__)),validation_sha256=bench.sha(HERE/"rustlib_prefix_study.py"))
    with (a.out/(prefix+"freeze.json")).open("x") as f:
        json.dump(freeze,f,indent=2)
        f.write("\n")
    published = HERE/(prefix+"inputs.tsv")
    destination = a.out/published.name
    with patch.object(tune_study,"SEEDS",SEEDS),patch.object(bench,"SEEDS",SEEDS):
        if published.exists() and published != destination:
            panel = bench.read_panel(published)
            expected = [[str(s),str(i),str(w),f"{n:x}",f"{p:x}",f"{q:x}"] for s,i,w,n,p,q in bench.generated_cases()]
            assert [[r[k] for k in bench.FIELDS] for r in panel] == expected
            with destination.open("xb") as f:
                f.write(published.read_bytes())
        else:
            panel = tune_study.generate_holdout(a,set(),destination)
    names = ("combined","first_curve")
    raw = []
    flags = collections.defaultdict(set)
    timed = []
    for rep, order in enumerate(ORDERS):
        seq = panel[::-1] if rep % 2 else panel[:]
        off = 47*rep % len(seq)
        for slot,mode in enumerate(order):
            for row in run(binary,seq[off:]+seq[:off],mode,env):
                seed,i = row["seed"],row["id"]
                bits,hit,ns,wall,cpu = (int(row[k]) for k in ("bits","prefix_hit","prefix_ns","wall_ns","cpu_ns"))
                raw.append((rep,slot,names[mode],seed,i,bits,hit,ns,wall,cpu))
                flags[mode,seed,i].add(hit)
                timed.append(("general",rep,slot,names[mode],seed,i,bits,0,wall,cpu))
    assert len(raw)==2112 and len(flags)==264 and all(len(x)==1 for x in flags.values())
    with gzip.open(a.out/(prefix+"cases.tsv.gz"),"xt") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("round slot method seed id bits prefix_hit prefix_ns wall_ns cpu_ns".split())
        w.writerows(raw)
    vals = tune_study.medians(timed)
    bench.write_table(a.out/(prefix+"summary.tsv"),
                     "stage policy bits n baseline candidate baseline_us candidate_us ratio lo95 hi95 candidate_wins",
                     tune_study.paired("fresh","general",*names,vals))

    original = bench.read_panel(HERE.parent/"tifa104/root_product-inputs.tsv")
    with (HERE/"rustlib_prefix-routes.tsv").open() as f:
        expected = {(r["seed"],r["id"]):int(r["curve_number"]) for r in csv.DictReader(f,delimiter="\t")
                    if r["route"]=="ECM"}
    subset = [r for r in original if (r["seed"],r["id"]) in expected]
    for r in run(binary,subset,1,env):
        assert int(r["prefix_hit"]) == int(expected[r["seed"],r["id"]]==1)
    assert len(subset) == 17


if __name__ == "__main__":
    main()
