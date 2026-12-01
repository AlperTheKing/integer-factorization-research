"""Check selection certificates against raw request receipts without solving an LP."""
import argparse
import csv
import gzip
import json
from collections import Counter, defaultdict
from fractions import Fraction as Q
from pathlib import Path
from statistics import median


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def raw_medians(path, panel):
    samples = defaultdict(dict)
    with gzip.open(path, "rt") as stream:
        for block in map(json.loads, stream):
            if block.get("phase", "warm") != "warm":
                continue
            require(str(block["status"]) == "0", "failed warm block")
            for line in block["lines"]:
                _, n, p, q, wall, _, ps, qs, *_ = line.split()
                fixture = panel[n]
                require(int(p, 16) * int(q, 16) == int(n, 16) and
                        (p, q) == (fixture["p_hex"], fixture["q_hex"]) and
                        {ps, qs} <= {"1", "2"}, "wrong returned endpoint")
                if fixture["group"] != "balanced":
                    continue
                key = (block["arm"], int(block["workers"]), n)
                require(block["repeat"] not in samples[key], "duplicate repeat")
                samples[key][block["repeat"]] = int(wall)
    require(all(len(s) == 3 for s in samples.values()), "incomplete timings")
    return {key: median(s.values()) for key, s in samples.items()}


def witness(cert, unit, table, base):
    weights = {k: Q(v) for k, v in cert[f"attaining_{unit}_frequencies"].items()}
    mix = {a: Q(v) for a, v in cert["upper_bound_method_mixture"].items()}
    value = Q(cert["speedup"])
    require(all(v >= 0 for v in [*weights.values(), *mix.values()]) and
            sum(weights.values()) == sum(mix.values()) == 1, "invalid probabilities")
    for i in table:
        require(sum(v * table[i][a] for a, v in mix.items()) <= value * base[i], "upper bound")
    arms = next(iter(table.values()))
    least = min(sum(v * table[i][a] for i, v in weights.items()) for a in arms)
    require(least == value * sum(v * base[i] for i, v in weights.items()), "attainment")


def check_group(g, times):
    arms = list(next(iter(times.values())))
    totals = {a: sum(r[a] for r in times.values()) for a in arms}
    base = sum(min(r.values()) for r in times.values())
    wins = Counter(a for r in times.values() for a in arms if r[a] == min(r.values()))
    second = [Q(sorted(r.values())[1], min(r.values())) for r in times.values() if len(r) > 1]
    require(g["inputs"] == len(times) and g["method_total_ns"] == totals and
            g["perfect_selector_ns"] == base and Q(g["speedup"]) == Q(min(totals.values()), base) and
            set(g["best_fixed"]) == {a for a in arms if totals[a] == min(totals.values())} and
            dict(wins) == g["first_places_including_ties"] and
            g["smallest_runner_up_over_first"] == (str(min(second)) if second else None), "summary")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["result", "receipts", "manifest"]:
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    with args.manifest.open() as stream:
        panel = {r["n_hex"]: r for r in csv.DictReader(stream, delimiter="\t")}
    times = raw_medians(args.receipts, panel)
    portfolios = json.loads(args.result.read_text())["portfolios"]
    for name, result in portfolios.items():
        equal = result["equal_input_frequencies"]
        arms = equal["method_total_ns"]
        cap = int(name.split("_")[-1])
        configs = {a: (a.rsplit("/", 1)[0], int(a.rsplit("/", 1)[1]))
                   if "at_most" in name else (a, cap) for a in arms}
        per_input = {n: {a: times[arm, workers, n] for a, (arm, workers) in configs.items()}
                     for n, row in panel.items() if row["group"] == "balanced"}
        check_group(equal, per_input)
        best = {n: min(r.values()) for n, r in per_input.items()}
        witness(result["max_over_input_frequencies"], "input", per_input, best)
        width_costs, width_best = {}, {}
        width_selector_ns = 0
        for width in sorted({panel[n]["bits"] for n in per_input}):
            subset = {n: r for n, r in per_input.items() if panel[n]["bits"] == width}
            check_group(result["by_width"][width], subset)
            totals = {a: sum(r[a] for r in subset.values()) for a in arms}
            width_selector_ns += min(totals.values())
            width_costs[width] = {a: Q(t, len(subset)) for a, t in totals.items()}
            width_best[width] = Q(sum(best[n] for n in subset), len(subset))
        require(equal["width_selector_ns"] == width_selector_ns and
                Q(equal["width_selector_speedup"]) == Q(min(arms.values()), width_selector_ns),
                "width-only total")
        witness(result["max_over_width_frequencies"], "width", width_costs, width_best)
        witness(result["width_selector_max_over_width_frequencies"], "width", width_costs,
                {w: min(r.values()) for w, r in width_costs.items()})
    print(f"{len(portfolios)} portfolios verified against raw warm receipts")


if __name__ == "__main__":
    main()
