"""Summarize complete paired calls, weighting each selected integer equally."""
import csv
import sys
from collections import defaultdict
from random import Random
from statistics import mean, median

from bench_inputs import inputs


METHODS = ("coeff", "direct", "compact", "flint")


def read_complete(path):
    wall = defaultdict(list)
    cpu = defaultdict(list)
    attempts = defaultdict(set)
    observations = set()
    slots = set()
    panel = {n: (j, p, q) for n, j, p, q in inputs()}
    with open(path) as source:
        for row in csv.DictReader(source, delimiter="\t"):
            n = int(row["n"])
            j, p, q = panel[n]
            assert int(row["j"]) == j and int(row["bits"]) == n.bit_length()
            assert (int(row["factor_lo"]), int(row["factor_hi"])) == (p, q)
            method = row["method"]
            rep, position = int(row["repetition"]), int(row["position"])
            assert method in METHODS and 1 <= rep <= 8 and 1 <= position <= 4
            assert (n, rep, method) not in observations and (n, rep, position) not in slots
            observations.add((n, rep, method))
            slots.add((n, rep, position))
            wall[n, method].append(int(row["wall_ns"]))
            cpu[n, method].append(int(row["thread_cpu_ns"]))
            if method in ("direct", "compact"):
                attempts[method].add(int(row["precision_attempts"]))
    assert len(observations) == len(panel) * 8 * len(METHODS)
    wall_medians = {key: median(samples) for key, samples in wall.items()}
    cpu_medians = {key: median(samples) for key, samples in cpu.items()}
    return panel, wall_medians, cpu_medians, attempts


def ratio(rows, times, base, target):
    return sum(times[n, base] for n in rows) / sum(times[n, target] for n in rows)


def interval(rows, times, panel, base, target):
    strata = defaultdict(list)
    for n in rows:
        strata[n.bit_length(), panel[n][0] == 0].append(n)
    rng = Random(270229)
    ratios = []
    for _ in range(10000):
        sample = [rng.choice(group) for group in strata.values() for _ in group]
        ratios.append(ratio(sample, times, base, target))
    ratios.sort()
    return ratios[249], ratios[9749]


def main():
    panel, times, cpu, attempts = read_complete(sys.argv[1])
    groups = [
        ("all", list(panel)),
        ("J=0", [n for n in panel if panel[n][0] == 0]),
        ("J!=0", [n for n in panel if panel[n][0] != 0]),
    ]
    for bits in (12, 14, 18, 20):
        groups.append((str(bits), [n for n in panel if n.bit_length() == bits]))
    for label, numbers in groups:
        print(label, "inputs", len(numbers), "mean of medians, microseconds, wall/thread CPU")
        for method in METHODS:
            wall_us = mean(times[n, method] for n in numbers) / 1000
            cpu_us = mean(cpu[n, method] for n in numbers) / 1000
            print(method, f"{wall_us:.4f}", f"{cpu_us:.4f}")
        for base, target in [("coeff", "compact"), ("direct", "compact"), ("compact", "flint")]:
            lo, hi = interval(numbers, times, panel, base, target)
            print(f"{base}/{target}", f"{ratio(numbers, times, base, target):.4f} [{lo:.4f}, {hi:.4f}]")
    print("attempts per invocation", dict(attempts))


if __name__ == "__main__":
    main()
