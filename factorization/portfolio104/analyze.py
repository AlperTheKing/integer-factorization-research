"""Summarize per-input measurements of complete, single-thread factorization policies."""

import argparse
import csv
import re
from collections import defaultdict
from dataclasses import dataclass, field
from statistics import median


HEADER = "seed panel input_id n_hex bits least_factor_bits omega method_id method wall_ns cpu_ns".split()
PANEL = re.compile(r"# panel seed=(\d+) panel=(\S+) count=(\d+) fnv1a_le16=([0-9a-fA-F]{16})")
REPETITIONS = 6


@dataclass
class Case:
    n: int
    bits: int
    least_bits: int
    omega: int
    samples: dict = field(default_factory=dict)


def ns_samples(text):
    values = tuple(map(int, text.split(",")))
    if len(values) != REPETITIONS or min(values) < 0:
        raise ValueError("expected six nonnegative nanosecond measurements")
    return values


def panel_hash(cases):
    value = 14695981039346656037
    for case in cases:
        for byte in case.n.to_bytes(16, "little"):
            value = ((value ^ byte) * 1099511628211) & 0xffffffffffffffff
    return f"{value:016x}"


def read_results(path):
    panels = defaultdict(dict)
    declared = {}
    names = {}
    methods = range(12)  # Original files predate the optional method_count field.
    header_seen = False
    with open(path, encoding="utf-8", newline="") as stream:
        for lineno, line in enumerate(stream, 1):
            line = line.rstrip("\r\n")
            if line.startswith("# method_count="):
                if header_seen:
                    raise ValueError("method count must precede samples")
                methods = range(int(line.split("=", 1)[1]))
                if not 1 <= len(methods) <= 100:
                    raise ValueError("invalid method count")
                continue
            if line.startswith("# panel "):
                match = PANEL.fullmatch(line)
                if not match:
                    raise ValueError(f"line {lineno}: malformed panel declaration")
                seed, panel, count, digest = match.groups()
                key = (int(seed), panel)
                if key in declared:
                    raise ValueError(f"line {lineno}: duplicate panel declaration")
                declared[key] = (int(count), digest.lower())
                continue
            if not line or line.startswith("#"):
                continue
            row = next(csv.reader([line], delimiter="\t"))
            if not header_seen:
                if row != HEADER:
                    raise ValueError(f"line {lineno}: unexpected column header")
                header_seen = True
                continue
            try:
                seed, panel, idx, hex_n, bits, least, omega, mid, name, wall, cpu = row
                seed, idx, bits, least, omega, mid = map(int, [seed, idx, bits, least, omega, mid])
                n = int(hex_n, 16)
                if (panel not in ("uniform", "three-prime", "two-prime") or idx < 0 or
                    not 2 <= n < 2**128 or bits != n.bit_length() or
                    not 2 <= least <= bits or not 1 <= omega <= bits or
                    omega * (least - 1) >= bits or (omega == 1 and least != bits) or
                    (panel == "three-prime" and (omega != 3 or least != bits // 3)) or
                    (panel == "two-prime" and (omega != 2 or least != bits // 2))):
                    raise ValueError("invalid input or factor composition")
                if mid not in methods or not name or names.setdefault(mid, name) != name:
                    raise ValueError("inconsistent method ID/name")
                group = panels[seed, panel]
                if idx not in group:
                    group[idx] = Case(n, bits, least, omega)
                case = group[idx]
                if (case.n, case.bits, case.least_bits, case.omega) != (n, bits, least, omega):
                    raise ValueError("input or factor composition changes between methods")
                if mid in case.samples:
                    raise ValueError("duplicate method for one input")
                case.samples[mid] = (ns_samples(wall), ns_samples(cpu))
            except ValueError as exc:
                raise ValueError(f"line {lineno}: {exc}") from exc
    if not panels or panels.keys() != declared.keys() or len(set(names.values())) != len(methods):
        raise ValueError("missing data, panel declaration, or distinct method names")
    populations = {population for _, population in panels}
    if not {"uniform", "three-prime"} <= populations:
        raise ValueError("the uniform and three-prime populations are required")
    for seed in {seed for seed, _ in panels}:
        if {name for s, name in panels if s == seed} != populations:
            raise ValueError(f"seed {seed}: incomplete set of populations")
    if len({count for count, _ in declared.values()}) != 1:
        raise ValueError("the run must use the same input count for every panel")
    cohorts = defaultdict(list)
    for key, group in sorted(panels.items()):
        count, digest = declared[key]
        if len(group) != count or group.keys() != set(range(count)):
            raise ValueError(f"{key}: input count or IDs differ from declaration")
        ordered = [group[i] for i in range(count)]
        if any(case.samples.keys() != set(methods) for case in ordered):
            raise ValueError(f"{key}: each input needs all declared policies")
        if panel_hash(ordered) != digest:
            raise ValueError(f"{key}: FNV-1a mismatch for little-endian 16-byte inputs")
        cohorts[key[1]].extend(ordered)
    return names, cohorts, len(panels)


def summarize(cases, clock):
    # Rows are inputs; each column is a complete method timed on that input.
    methods = sorted(cases[0].samples)
    full, half_mean = [], []
    ideal_total = cross_total = agreements = 0
    for case in cases:
        samples = [case.samples[m][clock] for m in methods]
        six = [median(s) for s in samples]
        odd = [median(s[::2]) for s in samples]
        even = [median(s[1::2]) for s in samples]
        odd_winner = min(methods, key=odd.__getitem__)
        even_winner = min(methods, key=even.__getitem__)
        cross_total += (even[odd_winner] + odd[even_winner]) / 2
        agreements += odd_winner == even_winner
        ideal_total += min(six)
        full.append(six)
        half_mean.append([(left + right) / 2 for left, right in zip(odd, even)])
    fixed_totals = list(map(sum, zip(*full)))
    winner = min(methods, key=fixed_totals.__getitem__)
    times = [row[winner] for row in full]
    n = len(cases)
    fixed = fixed_totals[winner]
    fixed_held = sum(row[winner] for row in half_mean)
    top_count = (n + 9) // 10
    top = sum(sorted(times, reverse=True)[:top_count])
    omega_time = [0.0] * 4
    for case, time in zip(cases, times):
        omega_time[min(case.omega, 4) - 1] += time
    return {
        "n": n, "means": [t / (1000 * n) for t in fixed_totals], "winner": winner,
        "fixed": fixed, "ideal": ideal_total, "cross": cross_total, "held": fixed_held,
        "agreement": agreements / n, "top_n": top_count, "top": top, "omega": omega_time,
    }


def ratio(a, b):
    return f"{a / b:.3f}" if b else "NA"


def percent(a, b):
    return f"{100 * a / b:.1f}" if b else "NA"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tsv", help="raw per-input portfolio TSV")
    args = parser.parse_args()
    try:
        names, cohorts, panels = read_results(args.tsv)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{args.tsv}: {exc}\n")
    methods = sorted(names)
    cohorts["pooled"] = [case for group in cohorts.values() for case in group]
    clocks = ("wall", "cpu")
    table = {(clock, group): summarize(cases, c) for c, clock in enumerate(clocks)
             for group, cases in cohorts.items()}
    n = len(cohorts["pooled"])
    print(f"Verified {panels} panel hashes, {n} input records, {n * len(methods)} method rows,"
          f" {n * len(methods) * REPETITIONS} measurements on each clock.")
    print("\nFixed methods: mean of per-input six-sample medians, microseconds per input.")
    print("method", *(f"{clock}/{group}" for clock, group in table), sep="\t")
    for m in methods:
        print(names[m], *(f"{v['means'][m]:.3f}" for v in table.values()), sep="\t")

    print("\nAll times below are microseconds per input. Pooled rows weight each input equally.")
    print("clock\tpopulation\tn\tbest_fixed\tfixed\tideal\tfixed/ideal\tfixed_held\tcrossfit\t"
          "fixed_held/crossfit\tcrossfit/ideal\tfold_agreement_%")
    for (clock, group), row in table.items():
        scale = 1000 * row["n"]
        print(clock, group, row["n"], names[row["winner"]], f"{row['fixed']/scale:.3f}",
              f"{row['ideal']/scale:.3f}", ratio(row["fixed"], row["ideal"]),
              f"{row['held']/scale:.3f}", f"{row['cross']/scale:.3f}", ratio(row["held"], row["cross"]),
              ratio(row["cross"], row["ideal"]), f"{100 * row['agreement']:.1f}", sep="\t")

    print("\nShares of the six-sample best fixed method's time, percent.")
    print("clock\tpopulation\ttop_count\ttop_time_%\tOmega1_%\tOmega2_%\tOmega3_%\tOmega4+_%")
    for (clock, group), row in table.items():
        print(clock, group, row["top_n"], percent(row["top"], row["fixed"]),
              *(percent(t, row["fixed"]) for t in row["omega"]), sep="\t")
    print("\nThe ideal chooses the lowest six-sample median on each input. Crossfit selects on "
          "odd repetitions and evaluates on even repetitions, then reverses the halves. "
          "Fixed_held evaluates the six-sample best fixed method on the same two held-out halves. "
          "Ties use the lowest method ID.")
    print("The selectors revisit the same inputs. They describe switching among these measured "
          "complete methods with their fixed seeds. Their speed ratios give no bound on new algorithms.")


if __name__ == "__main__":
    main()
