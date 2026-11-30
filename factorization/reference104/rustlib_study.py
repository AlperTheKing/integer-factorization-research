"""Recheck the frozen 132 factor pairs and rotate four single-threaded services."""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tifa104"))
import bench
from ext_study import payload
from joint_holdout import GRID_SHA
from memory import run as peak_rss
import tune_study

NAMES = ("combined_general", "yama_portable", "yama_upstream", "combined_balanced")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root-product", action="store_true",
                     help="use the newer packed-root and weighted-smoothness release and panel")
    for argument in (*NAMES, "grid", "build_json", "directory"):
        cli.add_argument(argument, type=lambda p: Path(p).resolve())
    a = cli.parse_args()
    out = a.directory
    out.mkdir(parents=True, exist_ok=True)
    study = "root_product" if a.root_product else "fill_runs"
    panel_path = HERE.parent / "tifa104" / f"{study}-inputs.tsv"
    panel_hash = ("45a9c35019d1e4388aba96bde8bd4c288aa2a32042fbc39df7d339ea98ceb48c"
                  if a.root_product else "801a0186e4bed8cd246f6cf5452638b0a91227255b80b56114346136e9716ce8")
    assert bench.sha(panel_path) == panel_hash
    prefix = "rustlib-root" if a.root_product else "rustlib"
    assert a.grid.name == "siqs.tuning" and bench.sha(a.grid) == GRID_SHA
    build = json.loads(a.build_json.read_text())
    paths = {k: getattr(a, k) for k in NAMES}
    for mode in ("upstream", "portable"):
        assert bench.sha(paths["yama_" + mode]) == build["binaries"][mode]
    panel = bench.read_panel(panel_path)
    assert len(panel) == 132
    for width in range(72, 105):
        assert sum(int(t["bits"]) == width for t in panel) == 4
    os.environ.update(TIFA_TUNING_DIR=str(a.grid.parent), OMP_NUM_THREADS="1", RAYON_NUM_THREADS="1")
    for engine in ("yama_portable", "yama_upstream"):
        smoke = subprocess.run([paths[engine]], input=payload(panel[:1]).encode(),
                               capture_output=True, check=True, timeout=30)
        if smoke.stderr:
            raise ValueError("expected silent library invocation")
    freeze = dict(primary="Yamaquasi Auto / combined TIFA generic, mean of per-input elapsed medians",
                  extra="upstream explicit SIMD vs portable; native balanced-input policy separately",
                  panel_sha256=panel_hash, grid_sha256=bench.sha(a.grid),
                  services={k: bench.sha(p) for k,p in paths.items()}, build=build)
    with (out / f"{prefix}-freeze.json").open("x") as f:
        json.dump(freeze, f, indent=2)
        f.write("\n")
    arms = {k:(v, a.grid) for k,v in paths.items()}
    cases, runs = tune_study.measure(panel, arms, "unhinted_and_balanced")
    assert not any(r[7] for r in cases) and len(cases) == 132 * 8 * len(arms)
    with gzip.open(out / f"{prefix}-cases.tsv.gz", "xt") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow("policy round slot engine seed id bits fallback wall_ns cpu_ns".split())
        w.writerows(cases)
    bench.write_table(out / f"{prefix}-runs.tsv", "policy round slot engine n fallback process_wall_ns", runs)
    data = payload(panel).encode()
    rss = []
    for i in range(len(paths)):
        for name in NAMES[i:] + NAMES[:i]:
            rss.append((i, name, len(panel), peak_rss(paths[name], data, panel)))
    bench.write_table(out / f"{prefix}-rss.tsv", "round engine n peak_bytes", rss)
    print("Timed work complete", flush=True)
    vals = tune_study.medians(cases)
    pairs = [("yama_upstream","combined_general"), ("yama_portable","combined_general"),
             ("yama_portable","yama_upstream"), ("combined_general","combined_balanced")]
    summary = (r for x,y in pairs for r in tune_study.paired("fixed_panel","one_thread",x,y,vals))
    bench.write_table(out / f"{prefix}-summary.tsv",
                     "stage mode bits n numerator denominator numerator_us denominator_us ratio lo95 hi95 slower_inputs", summary)


if __name__ == "__main__":
    main()
