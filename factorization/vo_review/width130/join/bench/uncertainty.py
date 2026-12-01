"""Holdout ratios against the fastest stock method in each paired stratified resample."""
from collections import defaultdict
import csv
import gzip
import json
import random
from statistics import median, quantiles

from timing import ARMS, HERE, REPS, STOCK, WIDTHS, check_selection, write_table


def main():
    check_selection()
    selection = json.loads((HERE.parent / "selection.json").read_text())
    candidates = list(dict.fromkeys([selection["primary"], selection["robust"]]))
    times = defaultdict(list)
    with gzip.open(HERE / "holdout.tsv.gz", "rt") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            if row["ok"] != "1" or row["split"] != "holdout":
                raise ValueError("unverified holdout call")
            times[int(row["width"]), int(row["idx"]), row["arm"]].append(int(row["service_ns"]))
    if len(times) != len(ARMS)*120 or any(len(v) != REPS for v in times.values()):
        raise ValueError("invalid input/arm cells")
    cells = {key: median(v) for key, v in times.items()}
    arms = (*STOCK, *candidates)
    # Twenty indices per width. Every arm receives exactly the same draw.
    vectors = {}
    for width in WIDTHS:
        ids = sorted({i for w, i, _ in cells if w == width})
        if len(ids) != 20:
            raise ValueError(("invalid stratum", width))
        vectors[width] = [[cells[width, i, a] for i in ids] for a in arms]
    estimates = defaultdict(list)
    rng = random.Random(0xFC0130)
    for rep in range(10000):
        pooled = [0]*len(arms)
        for width in WIDTHS:
            draw = [rng.randrange(20) for _ in range(20)]
            sums = [sum(v[i] for i in draw) for v in vectors[width]]
            for a, total in enumerate(sums):
                pooled[a] += total
            best = min(sums[:len(STOCK)])
            for pos, arm in enumerate(candidates, len(STOCK)):
                estimates[width, arm].append(best / sums[pos])
        for pos, arm in enumerate(candidates, len(STOCK)):
            estimates["all", arm].append(min(pooled[:len(STOCK)]) / pooled[pos])
    report = []
    for width in (*WIDTHS, "all"):
        widths = WIDTHS if width == "all" else (width,)
        sums = [sum(sum(vectors[w][a]) for w in widths) for a in range(len(arms))]
        best = min(range(len(STOCK)), key=sums.__getitem__)
        for pos, arm in enumerate(candidates, len(STOCK)):
            cuts = quantiles(estimates[width, arm], n=40, method="inclusive")
            wins = sum(x < y for w in widths for x, y in zip(vectors[w][pos], vectors[w][best]))
            report.append(dict(width=width, inputs=20*len(widths), candidate=arm, stock=arms[best],
                               ratio_stock_over_candidate=f"{sums[best]/sums[pos]:.6f}",
                               ci_2_5pct=f"{cuts[0]:.6f}", ci_97_5pct=f"{cuts[-1]:.6f}",
                               candidate_faster_inputs=wins))
    write_table(HERE / "holdout-intervals.tsv", report)


if __name__ == "__main__":
    main()
