"""Summarize the fixed panel with equal weight per integer."""
import collections
import csv
import gzip
from pathlib import Path
from statistics import median
import sys

root = Path(__file__).resolve().parent


def read(name):
    with gzip.open(root / name, "rt") as stream:
        yield from csv.DictReader(stream, delimiter="\t")


factors = {}
for row in read("factors.tsv.gz"):
    tokens = [token.split("@")[0].split("^") for token in row["prime_power_a4"].split(",")]
    factors[int(row["t"])] = [(int(p), int(e)) for p, e in tokens]

samples = collections.defaultdict(dict)
for row in read("timings.tsv.gz"):
    samples[int(row["t"]), row["arm"]][int(row["pass"])] = [
        int(row["kernel_ns"]), int(row["total_ns"])
    ]

out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
out.writerow(["panel", "count", "clock", "wheel_us", "quartic_us", "flint_us",
              "wheel_over_quartic", "quartic_over_flint", "quartic_over_flint_passes",
              "quartic_beats_flint", "ties_flint"])
for name, select in [
    ("all", lambda t: True),
    ("64-254", lambda t: t <= 254),
    ("256-510", lambda t: 256 <= t <= 510),
    ("512-1022", lambda t: 512 <= t <= 1022),
    ("1024-2048", lambda t: t >= 1024),
    ("primes", lambda t: factors[t] == [(t**4 - 10*t*t + 1, 1)]),
    ("composites", lambda t: factors[t] != [(t**4 - 10*t*t + 1, 1)]),
]:
    ts = sorted(t for t in factors if select(t))
    for clock, label in enumerate(["extract", "complete"]):
        data = {}
        for t in ts:
            for arm in ("wheel", "quartic", "flint"):
                series = samples[t, arm]
                assert set(series) == set(range(6))
                data[t, arm] = median(x[clock] for x in series.values())
        sums = [sum(data[t, arm] for t in ts) for arm in ("wheel", "quartic", "flint")]
        pass_ratios = []
        for run in range(6):
            a, b = [sum(samples[t, arm][run][clock] for t in ts) for arm in ("quartic", "flint")]
            pass_ratios.append(f"{a / b:.3f}")
        out.writerow([
            name, len(ts), label, *(f"{x / (1000*len(ts)):.4f}" for x in sums),
            f"{sums[0] / sums[1]:.3f}", f"{sums[1] / sums[2]:.3f}", ",".join(pass_ratios),
            sum(data[t, "quartic"] < data[t, "flint"] for t in ts),
            sum(data[t, "quartic"] == data[t, "flint"] for t in ts),
        ])
