"""Exact ceilings for the latency of free selection among measured complete methods."""
import argparse
import csv
import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
WORKERS = HERE.parents[1]
sys.path.insert(0, str(WORKERS.parent / "width130"))
from selection import matrix_game


def read_medians(path):
    with path.open() as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            value = (Fraction(row["wall_ns"]) if "wall_ns" in row
                     else Fraction(row["wall_ms"]) * 10**6)
            if value.denominator != 1:
                raise ValueError("median must resolve to integer nanoseconds")
            yield int(row["workers"]), row["arm"], row["n_hex"], int(row["bits"]), int(value)


def read_upstream(path):
    # The archived direct upstream comparison has receipts but no per-input median file.
    panel_path = WORKERS.parent / "family_order/transfer/inputs.tsv"
    with panel_path.open() as stream:
        panel = {r["n_hex"]: r for r in csv.DictReader(stream, delimiter="\t")}
    cells = defaultdict(dict)
    with gzip.open(path, "rt") as stream:
        for receipt in map(json.loads, stream):
            if receipt["status"] != "0" or len(receipt["lines"]) != 4:
                raise ValueError("invalid upstream block")
            for requested, line in zip(receipt["requests"], receipt["lines"], strict=True):
                mode, n, p, q, wall, cpu, ps, qs, fac, a4 = line.split()
                fixture = panel[requested]
                if (requested != n or mode != "retained1" or
                    (p, q) != (fixture["p_hex"], fixture["q_hex"]) or
                    {ps, qs} - {"1", "2"} or int(wall) < int(fac) + int(a4)):
                    raise ValueError("upstream endpoint mismatch")
                if fixture["group"] == "balanced":
                    key = (receipt["workers"], receipt["arm"], n, int(fixture["bits"]))
                    rep = receipt["repeat"]
                    if rep in cells[key]:
                        raise ValueError("duplicate upstream repeat")
                    cells[key][rep] = int(wall)
    if len(cells) != 36 or any(set(v) != {0, 1, 2} for v in cells.values()):
        raise ValueError("incomplete upstream matrix")
    for key, repeats in cells.items():
        yield *key, median(repeats.values())


def mix_certificate(arms, names, costs, base, unit):
    ratio = [[Fraction(c, b) for c in row] for row, b in zip(costs, base)]
    value, y, solver = matrix_game(ratio)
    unscaled = [p / b for p, b in zip(y, base)]
    weights = [p / sum(unscaled) for p in unscaled]
    # Check directly in untransformed time units, independently of the LP's pivot path.
    target = value * sum(p * b for p, b in zip(weights, base))
    if (sum(weights) != 1 or sum(solver) != 1 or min(weights + solver) < 0 or
        min(sum(p * c for p, c in zip(weights, col)) for col in zip(*costs)) != target or
        any(sum(q * c for q, c in zip(solver, row)) > value * b
            for row, b in zip(costs, base))):
        raise ValueError("failed witness in time units")
    return {"speedup": str(value),
            f"attaining_{unit}_frequencies": {str(w): str(p) for w, p in zip(names, weights) if p},
            "upper_bound_method_mixture": {arm: str(p) for arm, p in zip(arms, solver) if p}}


def describe(inputs, times, arms):
    totals = {a: sum(times[n][a] for n in inputs) for a in arms}
    fixed = min(totals.values())
    minima = {n: min(times[n].values()) for n in inputs}
    oracle = sum(minima.values())
    firsts = Counter(a for n in inputs for a in arms if times[n][a] == minima[n])
    # A tie for first has zero margin. A one-method portfolio has no runner-up.
    margins = [Fraction(sorted(times[n].values())[1], minima[n]) for n in inputs] if len(arms) > 1 else []
    return {"inputs": len(inputs), "method_total_ns": totals, "perfect_selector_ns": oracle,
            "best_fixed": [a for a in arms if totals[a] == fixed], "speedup": str(Fraction(fixed, oracle)),
            "first_places_including_ties": dict(sorted(firsts.items())),
            "smallest_runner_up_over_first": str(min(margins)) if margins else None}


def portfolio(rows):
    times = defaultdict(dict)
    width = {}
    for _, arm, n, bits, ns in rows:
        if ns <= 0 or arm in times[n] or (n in width and width[n] != bits) or int(n, 16).bit_length() != bits:
            raise ValueError(f"invalid timing cell: {arm}, {n}")
        times[n][arm] = ns
        width[n] = bits
    arms = sorted({arm for cell in times.values() for arm in cell})
    if any(set(cell) != set(arms) for cell in times.values()):
        raise ValueError("unpaired inputs")
    widths = sorted(set(width.values()))
    groups = {w: describe([n for n in times if width[n] == w], times, arms) for w in widths}
    equal = describe(list(times), times, arms)
    costs = [[Fraction(g["method_total_ns"][a], g["inputs"]) for a in arms] for g in groups.values()]
    base = [Fraction(g["perfect_selector_ns"], g["inputs"]) for g in groups.values()]
    width_total = sum(min(g["method_total_ns"].values()) for g in groups.values())
    equal["width_selector_ns"] = width_total
    equal["width_selector_speedup"] = str(Fraction(min(equal["method_total_ns"].values()), width_total))
    inputs = sorted(times)
    individual = [[times[n][a] for a in arms] for n in inputs]
    return {"equal_input_frequencies": equal, "by_width": groups,
            "max_over_width_frequencies": mix_certificate(arms, widths, costs, base, "width"),
            "width_selector_max_over_width_frequencies": mix_certificate(arms, widths, costs, list(map(min, costs)), "width"),
            "max_over_input_frequencies": mix_certificate(arms, inputs, individual, list(map(min, individual)), "input")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--upstream-receipts", action="store_true")
    args = parser.parse_args()
    rows = list(read_upstream(args.source) if args.upstream_receipts else read_medians(args.source))
    caps = sorted({r[0] for r in rows})
    if not caps:
        raise ValueError("empty input")
    portfolios = {f"workers_{w}": portfolio(r for r in rows if r[0] == w) for w in caps}
    if len(caps) > 1:
        allowed = [(w, f"{arm}/{w}", n, bits, ns) for w, arm, n, bits, ns in rows]
        portfolios[f"workers_at_most_{max(caps)}"] = portfolio(allowed)
    print(json.dumps({"source_sha256": hashlib.sha256(args.source.read_bytes()).hexdigest(),
                      "portfolios": portfolios}, indent=2))


if __name__ == "__main__":
    main()
