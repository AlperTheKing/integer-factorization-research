"""Verify panel coverage and summarize stored end-to-end factorization runs."""
import csv
import math
import statistics
from pathlib import Path


HERE = Path(__file__).resolve().parent


def rows(path):
    with path.open() as source:
        return list(csv.DictReader(source, delimiter="\t"))


def key(row):
    return tuple(int(row[col]) for col in ("seed", "id", "bits"))


def timing_file(path, methods, inputs):
    measurements = {method: {} for method in methods}
    for row in rows(path):
        method, case = row["method"], key(row)
        if case in measurements[method]:
            raise ValueError((method, case))
        clocks = {}
        for clock in ("wall_ns", "cpu_ns"):
            samples = [int(value) for value in row[clock].split(",")]
            if len(samples) != 12 or min(samples) <= 0:
                raise ValueError((method, case, clock))
            clocks[clock] = statistics.median(samples) / 1000
        measurements[method][case] = clocks
    if any(set(cases) != inputs for cases in measurements.values()):
        raise ValueError("incomplete timing panel")
    return measurements


def report(measurements, cases, label):
    for clock in ("wall_ns", "cpu_ns"):
        series = {name: [values[case][clock] for case in sorted(cases)]
                  for name, values in measurements.items()}
        means = {name: statistics.mean(values) for name, values in series.items()}
        ratio = means["disabled"] / means["cached"]
        residuals = [a - ratio * b for a, b in zip(series["disabled"], series["cached"])]
        se = statistics.stdev(residuals) / (means["cached"] * math.sqrt(len(cases)))
        print(label, clock, len(cases), *(f"{k}={v:.3f}us" for k, v in means.items()),
              f"ratio={ratio:.6f}", f"95%=[{ratio-1.96*se:.6f},{ratio+1.96*se:.6f}]")


def main():
    panel = rows(HERE.parent / "reference104/replication-inputs.tsv")
    inputs = {key(row) for row in panel}
    audit = rows(HERE / "native_qa.tsv")
    if len(inputs) != len(panel) or len(audit) != len(inputs) or {key(row) for row in audit} != inputs:
        raise ValueError("incomplete or duplicated audit inputs")
    four = timing_file(HERE / "native_times.tsv", ("stock", "classical", "disabled", "cached"), inputs)
    pair = timing_file(HERE / "native_paired.tsv", ("disabled", "cached"), inputs)
    report(four, inputs, "four-way")
    small = {case for case in inputs if case[2] <= 96}
    for label, cases in (("72-96", small), ("97-104", inputs-small), ("all", inputs)):
        print(label, "QA", *(sum(int(row[col]) for row in audit if key(row) in cases)
                             for col in ("polynomials", "builds", "compared_bytes")))
        report(pair, cases, label)
    for seed in sorted({case[0] for case in inputs}):
        report(pair, {case for case in inputs if case[0] == seed}, str(seed))


if __name__ == "__main__":
    main()
