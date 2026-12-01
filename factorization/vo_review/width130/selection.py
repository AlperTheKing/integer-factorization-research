"""Exact optimal speed ratios for distributions on the archived timing matrix."""
import argparse
import csv
from fractions import Fraction as Q
import gzip
import hashlib
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ARMS = ("full_scalar", "full_default", "msiqs", "flint", "tifa")
WIDTHS = (18, 28, 38, 48, 58, 65)


def read_times(path=HERE / "calls.tsv.gz"):
    data = {}
    with gzip.open(path, "rt") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["arm"] not in ARMS:
                continue
            key = (r["panel"], int(r["width"]), int(r["idx"]), r["arm"], int(r["rep"]))
            ns = int(r["full_ns"])
            if key in data or r["ok"] != "1" or ns <= 0:
                raise ValueError(("invalid timing", key))
            data[key] = ns
    keys = [(p, w, i) for p in ("a", "b") for w in WIDTHS for i in range(5)]
    rows = [[tuple(data[key + (arm, rep)] for rep in range(3)) for arm in ARMS] for key in keys]
    if len(data) != len(keys)*len(ARMS)*3:
        raise ValueError("unexpected observations")
    return keys, rows


def matrix_game(payoff):
    """Solve max sum x subject to A x <= 1 by Bland's simplex rule."""
    n, m = len(payoff), len(payoff[0])
    basic = list(range(m, m+n))
    tab = [list(row) + [Q(i == k) for k in range(n)] + [Q(1)] for i, row in enumerate(payoff)]
    tab.append([Q(-1)]*m + [Q(0)]*(n+1))
    while (col := next((j for j, a in enumerate(tab[-1][:-1]) if a < 0), None)) is not None:
        leave = min((r[-1]/r[col], basic[i], i) for i, r in enumerate(tab[:-1]) if r[col] > 0)[2]
        pivot = tab[leave][col]
        tab[leave] = [a/pivot for a in tab[leave]]
        for i, row in enumerate(tab):
            if i != leave and row[col]:
                tab[i] = [a-row[col]*b for a, b in zip(row, tab[leave])]
        basic[leave] = col
    total = tab[-1][-1]
    z = [Q(0)]*m
    for i, j in enumerate(basic):
        if j < m:
            z[j] = tab[i][-1]/total
    y = [v/total for v in tab[-1][m:m+n]]
    v = 1/total
    if min(z+y) < 0 or sum(z) != 1 or sum(y) != 1:
        raise ValueError("invalid probability certificate")
    lower = min(sum(y[i]*payoff[i][j] for i in range(n)) for j in range(m))
    upper = max(sum(p*q for p, q in zip(row, z)) for row in payoff)
    if lower != v or upper != v:
        raise ValueError(("primal/dual certificate mismatch", lower, v, upper))
    return v, y, z


def cert(names, costs, baseline):
    A = [[Q(t, b) for t in row] for row, b in zip(costs, baseline)]
    v, y, z = matrix_game(A)
    weights = [p/b for p, b in zip(y, baseline)]
    mass = sum(weights)
    weights = [w/mass for w in weights]
    uniform = Q(min(map(sum, zip(*costs))), sum(baseline))
    return {"equal_weight_ratio": str(uniform), "max_ratio": str(v),
            "workload_weights": {n: str(p) for n, p in zip(names, weights) if p},
            "upper_bound_solver_weights": {n: str(p) for n, p in zip(ARMS, z) if p}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--calls", type=Path, default=HERE / "calls.tsv.gz")
    args = parser.parse_args()
    keys, samples = read_times(args.calls)
    names = [f"{p}/{w}/{i}" for p, w, i in keys]
    times = [[median(values) for values in row] for row in samples]
    best = list(map(min, times))
    groups = [[i for i, k in enumerate(keys) if k[1] == width] for width in WIDTHS]
    group_sums = [[sum(times[i][j] for i in g) for j in range(len(ARMS))] for g in groups]
    group_best = [sum(best[i] for i in g) for g in groups]
    width_names = list(map(str, WIDTHS))
    cells_hi = [[max(values) for values in row] for row in samples]
    row_lo = [min(min(values) for values in row) for row in samples]
    cases = {
        "input_mix": cert(names, times, best),
        "width_mix_with_input_oracle": cert(width_names, group_sums, group_best),
        "width_mix_with_width_oracle": cert(width_names, group_sums, list(map(min, group_sums))),
        "observed_range_upper_envelope": cert(names, cells_hi, row_lo),
    }
    totals = list(map(sum, zip(*times)))
    result = {"raw_sha256": hashlib.sha256(args.calls.read_bytes()).hexdigest(),
              "num_inputs": len(keys), "full_arms": list(ARMS),
              "equal_mix_totals_ns": dict(zip(ARMS, totals)),
              "input_oracle_total_ns": sum(best), "width_oracle_total_ns": sum(map(min, group_sums)),
              "cases": cases}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
