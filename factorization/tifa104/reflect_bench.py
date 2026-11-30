"""Paired tuned single-thread wall-time comparison for the root-reflection change."""
import argparse
from pathlib import Path

import bench
import tune_study


def run(stock, candidate, table, panel, prefix):
    if table.name != "siqs.tuning" or bench.sha(table) != "1343631adb817a7999b7786723111bb188d3c6eeb0cbc17d6300ccb7ef852013":
        raise ValueError("requires the frozen official grid as siqs.tuning")
    methods = {"merged": (stock.resolve(), table), "reflect": (candidate.resolve(), table)}
    pins = {k: bench.sha(program) for k, (program, _) in methods.items()}
    all_cases, all_runs = [], []
    for block in range(2):
        arms = dict(reversed(methods.items())) if block else methods
        rows = panel[31:] + panel[:31] if block else panel
        cases, runs = tune_study.measure(rows, arms, "matched")
        all_cases.extend((policy, rep + 4*block, *rest) for policy, rep, *rest in cases)
        all_runs.extend((policy, rep + 4*block, *rest) for policy, rep, *rest in runs)
    if pins != {k: bench.sha(program) for k, (program, _) in methods.items()}:
        raise ValueError("a binary changed during timing")
    med = tune_study.medians(all_cases)
    summary = list(tune_study.paired("reflect", "matched", "merged", "reflect", med))
    bench.write_table(Path(str(prefix) + "-summary.tsv"),
                      "study policy bits inputs A B A_us B_us A_div_B ci_low ci_high B_wins", summary)
    bench.write_table(Path(str(prefix) + "-cases.tsv"), "seed id bits merged_median_ns reflect_median_ns",
                      [(s, i, b, f"{med['merged'][s,i,b]*1000:.1f}", f"{med['reflect'][s,i,b]*1000:.1f}")
                       for s,i,b in sorted(med["merged"], key=lambda k:(int(k[0]),int(k[1])))])
    bench.write_table(Path(str(prefix) + "-runs.tsv"),
                      "policy round order method verified fallbacks process_wall_ns sha256",
                      [(*r, pins[r[3]]) for r in all_runs])
    for row in summary:
        print(*row, sep="\t")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("merged", "reflect", "table", "panel", "prefix"):
        p.add_argument(k, type=Path)
    a = p.parse_args()
    run(a.merged, a.reflect, a.table, bench.read_panel(a.panel), a.prefix)


if __name__ == "__main__":
    main()
