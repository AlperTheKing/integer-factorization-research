"""Paired ratios of mean input medians, resampling the 20 complete matched blocks."""
from collections import defaultdict
import csv
import gzip
from pathlib import Path
import random
from statistics import median, quantiles
import sys

HERE = Path(__file__).resolve().parent
N = 20
RESAMPLES = 10000
SEED = 0xB00C6020


def main():
    times = defaultdict(list)
    with gzip.open(HERE / "calls.tsv.gz", "rt") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row["ok"] != "1":
                raise ValueError("unverified service output")
            times[(row["arm"], int(row["shape"]), int(row["block"]))].append(int(row["service_ns"]))
    if len(times) != 360 or any(len(v) != 4 for v in times.values()):
        raise ValueError("incomplete panel")
    cells = {k: median(v) for k, v in times.items()}
    rng = random.Random(SEED)
    draws = [[rng.randrange(N) for _ in range(N)] for _ in range(RESAMPLES)]
    comparisons = []
    for shape in (1, 2, 4):
        for other in ("vo_default", "msiqs", "flint"):
            comparisons.append(((other, shape), ("tifa", shape)))
        comparisons.append((("first_vo", shape), ("first_tifa", shape)))
    for arm in ("tifa", "first_tifa", "vo_default", "first_vo"):
        for before, after in ((1, 2), (2, 4), (1, 4)):
            comparisons.append(((arm, before), (arm, after)))
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(("numerator_arm", "numerator_shape", "denominator_arm", "denominator_shape",
                     "blocks", "denominator_faster_blocks", "ratio_of_means",
                     "paired_bootstrap_2.5pct", "paired_bootstrap_97.5pct"))
    for (arm1, shape1), (arm2, shape2) in comparisons:
        left = [cells[(arm1, shape1, b)] for b in range(N)]
        right = [cells[(arm2, shape2, b)] for b in range(N)]
        ratio = sum(left) / sum(right)
        estimates = [sum(left[b] for b in d) / sum(right[b] for b in d) for d in draws]
        cuts = quantiles(estimates, n=40, method="inclusive")
        writer.writerow((arm1, shape1, arm2, shape2, N, sum(x > y for x, y in zip(left, right)),
                         f"{ratio:.5f}", f"{cuts[0]:.5f}", f"{cuts[-1]:.5f}"))


if __name__ == "__main__":
    main()
