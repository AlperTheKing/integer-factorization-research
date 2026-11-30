"""Freeze an input-only Yamaquasi p−1 prefix, generate a panel, then time all six orders."""
import argparse
import collections
import csv
import gzip
import io
import itertools
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"tifa104"))
import bench
import tune_study
from ext_study import payload
from joint_holdout import GRID_SHA

SEEDS = (443321,443333)
MODES = ("combined","auto_pm1","lower_bucket")


def run(binary, rows, mode, env):
    proc = subprocess.run([binary,str(mode)],input=payload(rows).encode(),capture_output=True,
                          check=True,timeout=90,env=env)
    if proc.stderr:
        raise ValueError(proc.stderr[:400])
    result = list(csv.DictReader(io.StringIO(proc.stdout.decode()),delimiter="\t"))
    for r, expected in zip(result,rows,strict=True):
        assert all(r[k] == expected[k] for k in bench.FIELDS) and r["fallback"] == "0"
        hit,ns,wall,cpu = [int(r[k]) for k in ("prefix_hit","prefix_ns","wall_ns","cpu_ns")]
        assert 0 < wall and 0 < cpu and 0 <= ns <= wall and hit in (0,1)
        assert (mode != 0 and ns > 0) or (mode == 0 and hit == ns == 0)
    return result


def replay(binary, env, out):
    original = bench.read_panel(HERE.parent/"tifa104/root_product-inputs.tsv")
    yama = collections.defaultdict(list)
    with gzip.open(HERE/"rustlib-root-cases.tsv.gz","rt") as f:
        for r in csv.DictReader(f,delimiter="\t"):
            yama[r["engine"],r["seed"],r["id"]].append(int(r["wall_ns"]))
    rows = []
    for a,b in zip(run(binary,original,1,env),run(binary,original,2,env),strict=True):
        key = (a["seed"],a["id"])
        fast = statistics.median(yama["yama_upstream",*key]) < statistics.median(yama["combined_general",*key])
        rows.append((*key,a["bits"],int(fast),a["prefix_hit"],b["prefix_hit"]))
    assert sum(x[3] for x in rows) == 18
    bench.write_table(out/"rustlib_prefix-replay.tsv","seed id bits upstream_auto_won full_hit lower_hit",rows)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("build", "grid", "pari", "out"):
        cli.add_argument(name,type=lambda x:Path(x).resolve())
    a = cli.parse_args()
    binary = a.build/"service"
    meta = json.loads((a.build/"build.json").read_text())
    assert bench.sha(binary) == meta["hashes"]["service"] and bench.sha(a.grid)==GRID_SHA
    a.out.mkdir(exist_ok=True,parents=True)
    manifest = dict(seeds=SEEDS, orders=list(itertools.permutations(MODES)), budgets="native pm1_auto and exactly one upstream budget smaller at every width",
                    metric="mean per-input elapsed medians on all 132; compare against direct combined general",
                    widths="4 per bit 72–104", builder=meta, grid_sha256=bench.sha(a.grid),
                    schedule_sha256=bench.sha(Path(__file__)), pari_sha256=bench.sha(a.pari))
    with (a.out/"rustlib_prefix-freeze.json").open("x") as f:
        json.dump(manifest,f,indent=2)
        f.write("\n")
    published = HERE/"rustlib_prefix-inputs.tsv"
    destination = a.out/published.name
    with patch.object(tune_study,"SEEDS",SEEDS),patch.object(bench,"SEEDS",SEEDS):
        if published.exists() and published != destination:
            panel = bench.read_panel(published)
            wanted = [[str(s),str(i),str(w),f"{n:x}",f"{p:x}",f"{q:x}"] for s,i,w,n,p,q in bench.generated_cases()]
            assert [[r[k] for k in bench.FIELDS] for r in panel] == wanted
            with destination.open("xb") as f:
                f.write(published.read_bytes())
        else:
            panel = tune_study.generate_holdout(a,set(),destination)
    env = dict(os.environ,TIFA_TUNING_DIR=str(a.grid.parent),OMP_NUM_THREADS="1",RAYON_NUM_THREADS="1")
    rows = []
    for r,order in enumerate(itertools.permutations(range(3))):
        sequence = list(reversed(panel)) if r % 2 else panel[:]
        shift = 47*r % len(sequence)
        for slot,mode in enumerate(order):
            for v in run(binary,sequence[shift:]+sequence[:shift],mode,env):
                rows.append((r,slot,MODES[mode],v["seed"],v["id"],int(v["bits"]),
                             *[int(v[k]) for k in ("prefix_hit","prefix_ns","wall_ns","cpu_ns")]))
    with gzip.open(a.out/"rustlib_prefix-cases.tsv.gz","xt") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow("round slot method seed id bits prefix_hit prefix_ns wall_ns cpu_ns".split())
        w.writerows(rows)
    replay(binary,env,a.out)
    expected = collections.defaultdict(set)
    translated = []
    for r,slot,method,seed,i,bits,hit,ns,wall,cpu in rows:
        expected[method,seed,i].add(hit)
        translated.append(("general",r,slot,method,seed,i,bits,0,wall,cpu))
    assert len(expected) == 396 and all(len(v)==1 for v in expected.values())
    vals = tune_study.medians(translated)
    comparisons = (r for mode in MODES[1:]
                   for r in tune_study.paired("fresh","general","combined",mode,vals))
    bench.write_table(a.out/"rustlib_prefix-summary.tsv",
                     "stage policy bits n baseline candidate baseline_us candidate_us ratio lo95 hi95 candidate_wins",
                     comparisons)


if __name__ == "__main__":
    main()
