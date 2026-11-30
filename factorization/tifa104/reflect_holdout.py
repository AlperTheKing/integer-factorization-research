"""Freeze all three variants in two policies before generating the root-reflection holdout."""
import argparse
import csv
import gzip
import json
from pathlib import Path

import bench
import tune_study


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("stock_default", "stock_balanced", "merged", "reflect", "table", "pari", "out"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    a.out.mkdir()
    here = Path(__file__).resolve().parent
    programs = {"stock_default":a.stock_default, "stock_balanced":a.stock_balanced}
    for engine in ("merged", "reflect"):
        for policy in tune_study.POLICIES:
            programs[f"{engine}_{policy}"] = getattr(a,engine) / f"service-{policy}"
    programs = {k:v.resolve() for k,v in programs.items()}
    if a.table.name != "siqs.tuning" or bench.sha(a.table) != "1343631adb817a7999b7786723111bb188d3c6eeb0cbc17d6300ccb7ef852013":
        raise ValueError("unexpected official table")
    tune_study.SEEDS = (114211,114223)
    pinned = {k:bench.sha(v) for k,v in (programs|{"grid":a.table}).items()}
    with (a.out/"freeze.json").open("x") as out:
        json.dump(dict(sha256=pinned, seeds=tune_study.SEEDS, rounds=6,
                       study_sha256=bench.sha(Path(tune_study.__file__)),
                       wrapper_sha256=bench.sha(Path(__file__))), out, indent=2)
        out.write("\n")
    archive = here / "reflect-holdout-inputs.tsv"
    if archive.is_file():
        bench.SEEDS = tune_study.SEEDS
        reproduced = [(str(s),str(i),str(b),f"{n:x}",f"{p:x}",f"{q:x}") for s,i,b,n,p,q in bench.generated_cases()]
        panel = bench.read_panel(archive)
        if [tuple(r[k] for k in bench.FIELDS) for r in panel] != reproduced:
            raise ValueError("stored holdout differs from regenerated labels")
        (a.out/"inputs.tsv").write_bytes(archive.read_bytes())
    else:
        panel = tune_study.generate_holdout(a, set(), a.out/"inputs.tsv")
    all_cases, all_runs, stats = [], [], []
    for policy in tune_study.POLICIES:
        arms = {k:(programs[f"{k}_{policy}"], a.table) for k in ("stock", "merged", "reflect")}
        data, runs = tune_study.measure(panel, arms, policy)
        all_cases.extend(data)
        all_runs.extend(runs)
        medians = tune_study.medians(data)
        for first, second in (("merged","reflect"),("stock","merged"),("stock","reflect")):
            stats.extend(tune_study.paired("holdout",policy,first,second,medians))
    if pinned != {k:bench.sha(v) for k,v in (programs|{"grid":a.table}).items()}:
        raise ValueError("a frozen file changed")
    with gzip.open(a.out/"cases.tsv.gz","xt") as out:
        items=csv.writer(out, delimiter="\t", lineterminator="\n")
        items.writerow("policy round order engine seed id bits fallback wall_ns cpu_ns".split())
        items.writerows(all_cases)
    bench.write_table(a.out/"runs.tsv","policy round order engine verified fallbacks process_wall_ns",all_runs)
    bench.write_table(a.out/"summary.tsv","stage policy bits inputs A B A_us B_us A_div_B ci_low ci_high B_wins",stats)


if __name__=="__main__":
    main()
