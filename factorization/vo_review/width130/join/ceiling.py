"""Finite width-mixture ceilings from paid, paired holdout calls."""
from collections import defaultdict
import csv
from fractions import Fraction
import gzip
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("width_selection", HERE.parent / "selection.py")
selection = importlib.util.module_from_spec(spec)
spec.loader.exec_module(selection)
STOCK = ("tifa", "vo_default", "msiqs")
CANDIDATES = tuple(f"join{k}" for k in (0, 2, 4, 7, 11))
WIDTHS = selection.WIDTHS


def bounds(stock_costs, cost):
    ratios = [[Fraction(t, base) for t in row] for row, base in zip(stock_costs, cost)]
    best, normalized, dual = selection.matrix_game(ratios)
    weights = [y/b for y,b in zip(normalized, cost)]
    total = sum(weights)
    worst = min(min(row) for row in ratios)
    return {
        "equal_width_speed_ratio": str(Fraction(min(map(sum, zip(*stock_costs))), sum(cost))),
        "min_over_width_mixtures": str(worst),
        "max_over_width_mixtures": str(best),
        "attaining_mix": {w: str(v/total) for w, v in zip(WIDTHS, weights) if v},
        "dual_reference_weights": {arm: str(v) for arm,v in zip(STOCK, dual) if v},
    }


def read(split):
    observations = defaultdict(list)
    with gzip.open(HERE/f"bench/{split}.tsv.gz", "rt") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["split"] != split or r["ok"] != "1":
                raise ValueError(r)
            observations[(int(r["idx"]), r["arm"])].append(int(r["service_ns"]))
    with (HERE/"inputs.tsv").open() as f:
        groups = defaultdict(list)
        for r in csv.DictReader(f, delimiter="\t"):
            if r["split"] == split:
                groups[int(r["width"])].append(int(r["idx"]))
    arms = STOCK + CANDIDATES
    cost = {}
    for ids in groups.values():
        if len(ids) != (10 if split == "train" else 20):
            raise ValueError("incomplete width")
        for i in ids:
            for a in arms:
                four = sorted(observations.pop((i,a)))
                if len(four) != 4 or four[0] <= 0:
                    raise ValueError((i,a,four))
                cost[i,a] = four[1] + four[2]
    if observations or set(groups) != set(WIDTHS):
        raise ValueError("unexpected rows")
    means2 = [[sum(cost[i,a] for i in groups[w]) for a in arms] for w in WIDTHS]
    return groups, cost, means2


def regrets(width_totals):
    return [[Fraction(t, min(row[:len(STOCK)])) for t in row[len(STOCK):]] for row in width_totals]


def best_lottery(game):
    value, dual, weights = selection.matrix_game(game)
    # The solver checks both sides of the game. Also compare each pure cutoff.
    pure = min(max(row[k] for row in game) for k in range(len(CANDIDATES)))
    return weights, {
        "minimax_slowdown": str(value),
        "best_pure_slowdown": str(pure),
        "curve_cap_weights": {a:str(x) for a,x in zip(CANDIDATES,weights) if x},
        "dual_width_weights": {str(w):str(x) for w,x in zip(WIDTHS,dual) if x},
    }


def main():
    chosen = json.loads((HERE/"selection.json").read_text())["primary"]
    _, _, train = read("train")
    groups, cost, held = read("holdout")
    stock = [row[:len(STOCK)] for row in held]
    def per_width(fn):
        return [sum(fn(i) for i in groups[w]) for w in WIDTHS]
    policies = {
        chosen: per_width(lambda i: cost[i,chosen]),
        "free_choice_among_five_per_input": per_width(lambda i: min(cost[i,a] for a in CANDIDATES)),
        "free_choice_among_all_eight_per_input": per_width(lambda i: min(cost[i,a] for a in STOCK+CANDIDATES)),
    }
    results = {a:bounds(stock,c) for a,c in policies.items()}
    weights, training = best_lottery(regrets(train))
    holdout_game = regrets(held)
    _, optimum = best_lottery(holdout_game)
    transferred = max(sum(x*y for x,y in zip(row,weights)) for row in holdout_game)
    results["failure_only_stopping"] = {
        "train": training, "holdout_retrospective_optimum": optimum,
        "holdout_slowdown_at_training_weights": str(transferred),
    }
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
